"""
Tarang service layer.

The single source of truth for what the API returns. Both the local Flask server
and the Vercel serverless functions call these functions, so the two deploys
cannot drift apart.

The engine is loaded once from the precomputed pickle (data/engine_mandakini.pkl)
and kept at module scope. On a warm serverless invocation this is already in
memory; on a cold start it loads in under a second, instead of the ~14 s a full
rebuild would cost.
"""
import os

import engine as core
import cap as capmod
import glof as glofmod
import hindcast as hc

HERE = os.path.dirname(os.path.abspath(__file__))
PICKLE = os.path.join(HERE, "..", "data", "engine_mandakini.pkl")

_ENG = None


def engine():
    """The shared engine, loaded from the pickle on first use."""
    global _ENG
    if _ENG is None:
        if os.path.exists(PICKLE):
            _ENG = core.Engine.load(PICKLE)
        else:                                  # dev fallback: build it live
            _ENG = core.Engine("mandakini")
    return _ENG


# --------------------------------------------------------------------------
def settlements():
    eng = engine()
    dom_meta = {**eng.dom.meta,
                "cn_source": getattr(eng.dom, "cn_source",
                                     "slope/elevation heuristic")}
    return {"domain": dom_meta, "settlements": eng.settlement_summaries()}


def run(params):
    eng = engine()
    sc = core.Scenario(
        total_mm=float(params.get("total_mm", 100)),
        duration_min=float(params.get("duration_min", 60)),
        radius_km=float(params.get("radius_km", 8)),
        centre=params.get("centre") or None,
        soil_moisture=float(params.get("soil_moisture", 0.5)),
    )
    return eng.run(sc)


def cap(params):
    eng = engine()
    name = params.get("settlement")
    s = eng._by_name.get(name)
    if s is None:
        return None
    return capmod.build_cap(s.name, s.lat, s.lon, s.population, params,
                            params.get("scenario_label", ""))


def glof(params):
    eng = engine()
    rows = glofmod.run_glof(
        source=params.get("source", "Kedarnath"),
        volume_m3=float(params.get("volume_m3", glofmod.CHORABARI_VOLUME_M3)),
        peak_q=float(params.get("peak_q", 2.0 * glofmod.CHORABARI_AVG_Q)),
        eng=eng)
    return {"source": params.get("source", "Kedarnath"), "settlements": rows}


def hindcast(params):
    eng = engine()
    moisture = float(params.get("moisture", 0.8))
    a = hc.case_a_raw_imerg(eng, moisture, verbose=False)
    b = hc.case_b_gauge_cloudburst(eng, moisture, verbose=False)
    ked_a = next((w for w in a if w["settlement"] == hc.SITE), None)
    ked_b = next((w for w in b if w["settlement"] == hc.SITE), None)
    return {
        "site": hc.SITE,
        "gauge_total_mm": hc.GAUGE_TOTAL_MM,
        "raw_imerg": a,
        "gauge_anchored": b,
        "verdict": {
            "site": hc.SITE,
            "raw": ked_a, "anchored": ked_b,
            "note": ("The 06:45 17-Jun Chorabari lake burst was a GLOF, a "
                     "non-rainfall trigger, reproduced separately by the GLOF path."),
        },
    }


# ---- live monitoring ----------------------------------------------------
import live as livemod   # noqa: E402


def ingest(batch):
    livemod.STATE.ingest(batch, engine())
    return {"ok": True}


def live_state():
    return livemod.STATE.snapshot()


def sim_start(params=None):
    eng = engine()
    centre = (params or {}).get("centre", "Kedarnath")
    livemod.run_in_process(eng, eng.settlements, centre=centre,
                           speed=float((params or {}).get("speed", 0.6)))
    return {"ok": True, "started": True}


def sim_start_imerg(params=None):
    """Stream the freshest NASA GPM IMERG Early window through the monitor."""
    livemod.run_imerg_live(engine(),
                           hours_back=float((params or {}).get("hours", 8)),
                           speed=float((params or {}).get("speed", 1.0)))
    return {"ok": True, "started": True, "source": "imerg-early"}


def sim_stop():
    livemod.stop_in_process()
    return {"ok": True}


def sim_reset():
    livemod.stop_in_process()
    livemod.STATE.reset()
    return {"ok": True}


# ---- persistence / audit history ----------------------------------------
import store as storemod   # noqa: E402
storemod.init_db()


def history():
    return {"backend": storemod.backend_name(), "events": storemod.list_events()}


def history_detail(event_id):
    return storemod.get_event(int(event_id))


def sim_finish():
    """Record the current live event to the audit trail (used by the HTTP sim)."""
    snap = livemod.STATE.snapshot()
    livemod.STATE.finish()
    if snap["alerts"]:
        storemod.record_event(snap, source="field-stream")
    return {"ok": True, "recorded": bool(snap["alerts"])}


# ---- situation report (PDF) and alert dispatch --------------------------
import report as reportmod   # noqa: E402


def report_pdf(params):
    """Run the scenario and return a SITREP PDF as bytes."""
    res = run(params)
    return reportmod.build_sitrep(
        res, issued_by=params.get("issued_by", "District Disaster Management Officer"),
        district=params.get("district", "Rudraprayag"))


def dispatch(params):
    """Simulate dispatching an alert to residents (cell broadcast + SMS).

    No real messages are sent - this models the SACHET/telecom hand-off so the
    last mile is demonstrable. Recipients are estimated from population.
    """
    eng = engine()
    name = params.get("settlement")
    s = eng._by_name.get(name)
    if s is None:
        return None
    pop = s.population or 0
    recipients = int(pop * 0.85)          # ~85% mobile penetration
    band = params.get("alert", "RED")
    return {
        "settlement": name,
        "band": band,
        "recipients": recipients,
        "population": pop,
        "channels": ["Cell Broadcast (NDMA SACHET)", "SMS", "Siren"],
        "message": (f"{band} FLASH FLOOD ALERT for {name}. Move to high ground "
                    f"immediately, away from the river. - District Disaster Cell"),
        "simulated": True,
    }


# ---- evacuation routing + inundation extent ------------------------------
import evacuate as evac   # noqa: E402
import inundate as inun   # noqa: E402

_EVAC_CACHE = None


def evacuation():
    """Terrain-only, so computed once and cached for the process lifetime."""
    global _EVAC_CACHE
    if _EVAC_CACHE is None:
        eng = engine()
        _EVAC_CACHE = evac.routes_for(eng.dom, eng.settlements)
    return {"routes": _EVAC_CACHE}


def inundation_png(params):
    """Run the scenario and render its flood extent as a PNG overlay."""
    eng = engine()
    res = run(params)
    return inun.overlay_png(eng.dom, eng.settlements, res["settlements"])


# ---- accounts ------------------------------------------------------------
import users as usersmod   # noqa: E402
usersmod.init_db()


def auth_signup(d):
    return usersmod.signup(d or {})


def auth_login(d):
    d = d or {}
    return usersmod.login(d.get("email"), d.get("password"))


def auth_me(token):
    return usersmod.me(token)


def auth_logout(token):
    return usersmod.logout(token)


def auth_roles():
    return usersmod.ROLES


def auth_profile(token, d):
    u = usersmod.me(token)
    if u is None:
        return None
    return usersmod.update_profile(u["id"], d or {})


# ---- national watch: live risk across India + alert notifications ---------
import national as natmod   # noqa: E402
storemod.init_national()


def _persist_alert(a):
    storemod.add_national_alert(a)
    # first response is automatic: every account covering that state hears it
    try:
        if a.get("band") in ("RED", "ORANGE"):
            dispmod.auto_on_alert(a)
    except Exception:
        pass


import records as recmod   # noqa: E402
import contacts as cmod    # noqa: E402
import dispatch as dispmod  # noqa: E402
cmod.init_db()
dispmod.init_db()
recmod.RECORDS.start()
natmod.WATCH._on_alert = _persist_alert
natmod.WATCH.start()


def national():
    return natmod.WATCH.get()


def national_site(site_id):
    s = natmod.WATCH.site_series(site_id)
    snap = natmod.WATCH.get()
    row = next((r for r in snap["sites"] if r["id"] == site_id), None)
    if row is None:
        return None
    return {"site": row, "series": s,
            "history": recmod.RECORDS.nearby(row["lat"], row["lon"], 30)}


def records():
    return recmod.RECORDS.get()


def records_refresh():
    recmod.RECORDS.refresh()
    natmod.WATCH.evaluate()
    return {"ok": True, "status": recmod.RECORDS.status}


def public_summary():
    """Counts only, for the public landing page (no per-site detail)."""
    snap = natmod.WATCH.get()
    rec = recmod.RECORDS
    return {
        "updated": snap.get("updated"), "status": snap.get("status"),
        "summary": snap["summary"],
        "records": {"count": len(rec.events), "updated": rec.updated,
                    "deaths": sum(e.get("deaths") or 0 for e in rec.events),
                    "recent": rec.recent(6)},
        "users": usersmod.count(),
    }


def national_refresh():
    natmod.WATCH.refresh()
    return {"ok": True, "status": natmod.WATCH.status}


def national_drill(params):
    p = params or {}
    if p.get("clear"):
        natmod.WATCH.clear_drill(p.get("site_id"))
        return {"ok": True, "cleared": True}
    sid = p.get("site_id")
    if not sid:
        return {"ok": False, "error": "site_id required"}
    new = natmod.WATCH.drill(sid, mm_hr=float(p.get("mm_hr", 30)),
                             hours=int(p.get("hours", 4)))
    return {"ok": True, "alerts": new}


def national_locate(params):
    p = params or {}
    return natmod.locate(p.get("q"), p.get("lat"), p.get("lon"))


def alerts(after_id=0, limit=100):
    return {"alerts": storemod.list_national_alerts(after_id, limit)}


def alert_ack(alert_id, who):
    storemod.ack_national_alert(alert_id, who)
    return {"ok": True}


# ---- emergency dispatch, responder directory, notifications, advisories ----
DISPATCH_BANDS = ("YELLOW", "ORANGE", "RED")


def _site_for_dispatch(p):
    """Resolve the target: a monitored site id, or an ad-hoc place (lat/lon)."""
    sid = p.get("site_id")
    if sid and sid != "adhoc":
        snap = natmod.WATCH.get()
        row = next((r for r in snap["sites"] if r["id"] == sid), None)
        if row:
            return dict(row)
    site = p.get("site") or {}
    if site.get("lat") is not None:
        return dict(site)
    return None


def dispatch_send(p, user):
    site = _site_for_dispatch(p or {})
    if site is None:
        return None
    if p.get("band") in DISPATCH_BANDS:   # only the bands the panel offers
        site["band"] = p["band"]
    audience = [a for a in (p.get("audience") or ["responders"]) if a in ("responders", "public")]
    channels = p.get("channels") or ["inapp", "email", "sms", "telegram", "advisory", "cellbroadcast"]
    return dispmod.send(site, audience, channels, (user or {}).get("name", "operator"))


def dispatch_preview(p):
    site = _site_for_dispatch(p or {})
    if site is None:
        return None
    if p.get("band") in DISPATCH_BANDS:   # only the bands the panel offers
        site["band"] = p["band"]
    r = cmod.responders_for(site.get("state", ""), site.get("district"))
    return {"messages": dispmod.build_messages(site, "operator"),
            "responders": {"ndrf": r["ndrf"], "team": r["team"], "national": r["national"],
                           "district_roles": r["district_roles"],
                           "users": [{k: u.get(k) for k in ("name", "role", "district", "email", "phone", "telegram")} for u in r["users"]]},
            "channels": dispmod.channel_status()}


def dispatch_log():
    return {"dispatches": dispmod.log(), "channels": dispmod.channel_status()}


def contacts_list(state=None):
    return {"contacts": cmod.list_all(state), "kinds": cmod.KINDS,
            "national": cmod.SEED["national"], "ndrf": cmod.SEED["ndrf"],
            "district_roles": cmod.SEED["district_roles"]}


def contacts_add(d, user):
    return {"id": cmod.add(d or {}, (user or {}).get("name", "operator"))}


def contacts_delete(cid):
    cmod.delete(cid)
    return {"ok": True}


def notifications(user, after_id=0):
    return {"notifications": dispmod.notifications_for(user["id"], after_id)}


def notification_read(user, nid):
    dispmod.mark_read(user["id"], nid)
    return {"ok": True}


def public_advisories():
    return {"advisories": dispmod.active_advisories()}


def advisory_withdraw(aid):
    dispmod.withdraw_advisory(aid)
    return {"ok": True}
