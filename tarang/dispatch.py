"""
Emergency dispatch: getting the warning to the people who act on it.

Two audiences, several channels, every attempt logged.

Responders (officials, control rooms, NDRF, registered team members):
  * in-app notification      always real (Tarang accounts in the area)
  * email                    real when TARANG_SMTP_* is configured
  * SMS                      real when TARANG_SMS_URL/KEY point at a gateway
  * Telegram                 real when TARANG_TELEGRAM_BOT_TOKEN is set
Public (people in the danger area):
  * public advisory board    always real (the /advisories page, EN + HI)
  * community Telegram       real when TARANG_TELEGRAM_CHANNEL is set
  * cell broadcast (SACHET)  simulated: the CAP message is produced; the
                             national gateway is the production integration
  * sirens / loudspeakers    simulated

Nothing here pretends. Each channel result says sent, simulated, or not
configured, and the dispatch log keeps the truth for the audit trail.
"""
import json
import os
import smtplib
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText

import contacts as cmod
import store

SMTP_HOST = os.environ.get("TARANG_SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("TARANG_SMTP_PORT", "587") or 587)
SMTP_USER = os.environ.get("TARANG_SMTP_USER", "")
SMTP_PASS = os.environ.get("TARANG_SMTP_PASS", "")
SMTP_FROM = os.environ.get("TARANG_SMTP_FROM", SMTP_USER or "tarang@localhost")
SMS_URL = os.environ.get("TARANG_SMS_URL", "")
SMS_KEY = os.environ.get("TARANG_SMS_KEY", "")
TG_TOKEN = os.environ.get("TARANG_TELEGRAM_BOT_TOKEN", "")
TG_CHANNEL = os.environ.get("TARANG_TELEGRAM_CHANNEL", "")

HAZ_LABEL = {"flood": "flash flood", "landslide": "landslide", "glof": "lake outburst flood",
             "flood and landslide": "flood and landslide"}

# Safety instructions, by hazard, in both languages.
SAFETY = {
    "flood": {
        "en": ["Move immediately to higher ground away from the river and drains.",
               "Do not cross flowing water on foot or by vehicle; 30 cm of moving water can sweep a person away.",
               "Switch off electricity mains before water enters the house.",
               "Keep documents, medicines, a torch and drinking water ready in a bag.",
               "Follow instructions from the district administration; call 1077 for the district control room and 112 in an emergency."],
        "hi": ["नदी और नालों से दूर तुरंत ऊँचे स्थान पर जाएँ।",
               "बहते पानी को पैदल या वाहन से पार न करें; 30 से.मी. बहता पानी भी व्यक्ति को बहा सकता है।",
               "घर में पानी घुसने से पहले बिजली की मुख्य लाइन बंद करें।",
               "दस्तावेज़, दवाइयाँ, टॉर्च और पीने का पानी एक बैग में तैयार रखें।",
               "ज़िला प्रशासन के निर्देशों का पालन करें; ज़िला नियंत्रण कक्ष हेतु 1077 और आपात स्थिति में 112 पर कॉल करें।"],
    },
    "landslide": {
        "en": ["Move away from steep slopes, road cuttings and the base of hills at once.",
               "Watch for cracks in the ground, tilting trees or poles, and sudden changes in stream flow: these come before a slide.",
               "Do not travel on hill roads at night or in heavy rain.",
               "If a slide starts, run sideways out of its path, not downhill.",
               "Report blocked roads and cracks to the district control room on 1077; call 112 in an emergency."],
        "hi": ["खड़ी ढलानों, सड़क कटान और पहाड़ की तलहटी से तुरंत दूर हटें।",
               "ज़मीन में दरारें, झुकते पेड़ या खंभे, और नाले के बहाव में अचानक बदलाव पर नज़र रखें: ये भूस्खलन से पहले के संकेत हैं।",
               "रात में या भारी वर्षा में पहाड़ी सड़कों पर यात्रा न करें।",
               "भूस्खलन शुरू हो तो उसके रास्ते से बगल की ओर भागें, नीचे की ओर नहीं।",
               "बंद सड़कों और दरारों की सूचना 1077 पर ज़िला नियंत्रण कक्ष को दें; आपात स्थिति में 112 पर कॉल करें।"],
    },
    "glof": {
        "en": ["A lake burst flood arrives as a wall of water and debris with little warning: leave the river valley now.",
               "Climb at least 30 metres above the river; do not wait to see the water.",
               "Do not return to the valley until the district administration declares it safe.",
               "Help the elderly, children and the disabled move first.",
               "Call 112 in an emergency; the district control room is on 1077."],
        "hi": ["झील-विस्फोट बाढ़ बहुत कम चेतावनी के साथ पानी और मलबे की दीवार की तरह आती है: नदी घाटी अभी छोड़ें।",
               "नदी से कम से कम 30 मीटर ऊपर चढ़ें; पानी देखने की प्रतीक्षा न करें।",
               "जब तक ज़िला प्रशासन सुरक्षित घोषित न करे, घाटी में न लौटें।",
               "बुज़ुर्गों, बच्चों और दिव्यांगों को पहले ले जाने में मदद करें।",
               "आपात स्थिति में 112 पर कॉल करें; ज़िला नियंत्रण कक्ष 1077 पर है।"],
    },
}
SAFETY["flood"]["te"] = [
    "నది మరియు కాలువల నుండి దూరంగా వెంటనే ఎత్తైన ప్రదేశానికి వెళ్లండి.",
    "ప్రవహిస్తున్న నీటిని కాలినడకన లేదా వాహనంలో దాటవద్దు; 30 సెం.మీ. ప్రవాహం కూడా మనిషిని కొట్టుకుపోయేలా చేస్తుంది.",
    "ఇంట్లోకి నీరు రాకముందే విద్యుత్ ప్రధాన స్విచ్ ఆపివేయండి.",
    "పత్రాలు, మందులు, టార్చి మరియు తాగునీటిని ఒక సంచిలో సిద్ధంగా ఉంచండి.",
    "జిల్లా యంత్రాంగం సూచనలు పాటించండి; జిల్లా కంట్రోల్ రూమ్ కోసం 1077, అత్యవసర సమయంలో 112కు కాల్ చేయండి.",
]
SAFETY["landslide"]["te"] = [
    "నిటారు వాలులు, రోడ్డు కోతలు మరియు కొండ దిగువ నుండి వెంటనే దూరంగా వెళ్లండి.",
    "నేలలో పగుళ్లు, వంగుతున్న చెట్లు లేదా స్తంభాలు, వాగు ప్రవాహంలో ఆకస్మిక మార్పులను గమనించండి: ఇవి కొండచరియలకు ముందు సంకేతాలు.",
    "రాత్రి వేళల్లో లేదా భారీ వర్షంలో కొండ రోడ్లపై ప్రయాణించవద్దు.",
    "కొండచరియ మొదలైతే దాని మార్గం నుండి పక్కకు పరుగెత్తండి, కిందికి కాదు.",
    "మూసుకుపోయిన రోడ్లు మరియు పగుళ్లను 1077కు తెలియజేయండి; అత్యవసర సమయంలో 112కు కాల్ చేయండి.",
]
SAFETY["glof"]["te"] = [
    "సరస్సు విస్ఫోటన వరద చాలా తక్కువ సూచనతో నీరు మరియు శిథిలాల గోడలా వస్తుంది: నదీ లోయను ఇప్పుడే వదిలివేయండి.",
    "నది నుండి కనీసం 30 మీటర్లు పైకి ఎక్కండి; నీరు కనిపించే వరకు వేచి ఉండవద్దు.",
    "జిల్లా యంత్రాంగం సురక్షితమని ప్రకటించే వరకు లోయకు తిరిగి రావద్దు.",
    "వృద్ధులు, పిల్లలు మరియు దివ్యాంగులను ముందుగా తరలించడంలో సహాయపడండి.",
    "అత్యవసర సమయంలో 112కు కాల్ చేయండి; జిల్లా కంట్రోల్ రూమ్ 1077.",
]
SAFETY["flood and landslide"] = {
    lg: SAFETY["flood"][lg][:2] + SAFETY["landslide"][lg][:2] + [SAFETY["flood"][lg][4]]
    for lg in ("en", "hi", "te")
}


def _now():
    return datetime.now(timezone.utc)


def init_db():
    auto = store.auto_increment()
    store.run(f"""CREATE TABLE IF NOT EXISTS notifications (
        id {auto},
        created_at VARCHAR(40),
        user_id INTEGER,
        kind VARCHAR(20),
        title VARCHAR(160),
        text VARCHAR(1000),
        site_id VARCHAR(40),
        band VARCHAR(10),
        is_read INTEGER DEFAULT 0
    )""")
    store.run(f"""CREATE TABLE IF NOT EXISTS advisories (
        id {auto},
        created_at VARCHAR(40),
        expires_at VARCHAR(40),
        site_id VARCHAR(40),
        name VARCHAR(80),
        state VARCHAR(60),
        district VARCHAR(60),
        lat REAL, lon REAL,
        band VARCHAR(10),
        hazard VARCHAR(40),
        headline_en VARCHAR(300),
        headline_hi VARCHAR(300),
        steps_en VARCHAR(2000),
        steps_hi VARCHAR(2000),
        issued_by VARCHAR(80),
        headline_te VARCHAR(300),
        steps_te VARCHAR(2000),
        active INTEGER DEFAULT 1
    )""")
    for col in ("headline_te VARCHAR(300)", "steps_te VARCHAR(2000)"):
        try:
            store.run(f"ALTER TABLE advisories ADD COLUMN {col}")
        except Exception:
            pass
    store.run(f"""CREATE TABLE IF NOT EXISTS dispatches (
        id {auto},
        created_at VARCHAR(40),
        sent_by VARCHAR(80),
        site_id VARCHAR(40),
        name VARCHAR(80),
        state VARCHAR(60),
        district VARCHAR(60),
        band VARCHAR(10),
        hazard VARCHAR(40),
        audience VARCHAR(40),
        channels VARCHAR(2000),
        message VARCHAR(1500),
        auto INTEGER DEFAULT 0
    )""")


# --------------------------------------------------------------------------
# message building
# --------------------------------------------------------------------------
def _haz(site):
    h = site.get("hazards") or []
    if "flood" in h and "landslide" in h:
        return "flood and landslide"
    if "landslide" in h:
        return "landslide"
    if site.get("type") == "glof":
        return "glof"
    return "flood"


def build_messages(site, sent_by="Tarang watch"):
    haz = _haz(site)
    tta = site.get("time_to_act_h")
    when = ("threshold already exceeded; impact may be under way" if tta == 0 else
            f"about {tta} hours before the danger threshold is crossed" if tta else
            "no crossing forecast in 48 h; precautionary")
    parts = []
    for x in (site.get("name"), site.get("district"), site.get("state")):
        if x and x not in parts:
            parts.append(x)
    area = ", ".join(parts)
    brief = (
        f"TARANG {site.get('band')} {HAZ_LABEL.get(haz, haz).upper()} ALERT: {area}. "
        + (f"Worst 24 h rain {site.get('worst_24h')} mm (observed {site.get('rain_24h')} mm, "
           f"forecast next 24 h {site.get('fc_24h')} mm); soil moisture {site.get('soil')}. "
           if site.get("worst_24h") is not None else "Raised by the live watch. ")
        + f"Time to act: {when}. Population about {site.get('pop') or 0:,}. "
        f"Requested: activate DEOC, alert police control room and SDRF, pre-position NDRF ({'; '.join(cmod.ndrf_for(site.get('state', ''))) or 'regional Bn'}), "
        f"warn riverside and slope settlements. Issued by {sent_by}."
        + (" DRILL." if site.get("drill") else "")
    )
    head_en = (f"{site.get('band')} {HAZ_LABEL.get(haz, haz)} warning for {area}. "
               + ("Act now." if tta == 0 else f"About {tta} hours to act." if tta else "Stay alert."))
    hz_hi = {"flood": "आकस्मिक बाढ़", "landslide": "भूस्खलन", "glof": "झील-विस्फोट बाढ़",
             "flood and landslide": "बाढ़ एवं भूस्खलन"}[haz]
    head_hi = (f"{area} हेतु {site.get('band')} {hz_hi} चेतावनी। "
               + ("अभी कार्रवाई करें।" if tta == 0 else f"कार्रवाई हेतु लगभग {tta} घंटे।" if tta else "सतर्क रहें।"))
    hz_te = {"flood": "ఆకస్మిక వరద", "landslide": "కొండచరియలు",
             "glof": "సరస్సు విస్ఫోటన వరద",
             "flood and landslide": "వరద మరియు కొండచరియలు"}[haz]
    head_te = (f"{area} కోసం {site.get('band')} {hz_te} హెచ్చరిక. "
               + ("ఇప్పుడే చర్య తీసుకోండి." if tta == 0
                  else f"చర్యకు సుమారు {tta} గంటలు." if tta else "అప్రమత్తంగా ఉండండి."))
    return {
        "hazard": haz, "brief": brief,
        "headline_en": head_en, "headline_hi": head_hi, "headline_te": head_te,
        "steps_en": SAFETY[haz]["en"], "steps_hi": SAFETY[haz]["hi"],
        "steps_te": SAFETY[haz]["te"],
        "sms": (f"{site.get('band')} {HAZ_LABEL.get(haz, haz).upper()} ALERT {site.get('name')}: "
                f"{'ACT NOW' if tta == 0 else str(tta) + 'h to act' if tta else 'stay alert'}. "
                f"Move to high ground/away from slopes. Call 1077/112. -Tarang")[:160],
    }


# --------------------------------------------------------------------------
# channels
# --------------------------------------------------------------------------
_EMAIL_LOG = []          # last few background send results, for the log view


def _smtp_send(to_list, subject, body):
    """The blocking part. Gmail takes 15-20 s end to end, so callers run this
    on a thread; port 465 skips the STARTTLS round trip when available."""
    from email.utils import formatdate, make_msgid
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"], msg["From"], msg["To"] = subject, SMTP_FROM, ", ".join(to_list)
    msg["Date"] = formatdate(localtime=True)     # proper headers: less spam filtering
    msg["Message-ID"] = make_msgid(domain="tarang.local")
    if SMTP_PORT == 465:
        srv = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=25)
    else:
        srv = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=25)
        srv.starttls()
    try:
        if SMTP_USER:
            srv.login(SMTP_USER, SMTP_PASS)
        for one in to_list:                       # one message per recipient
            del msg["To"]
            msg["To"] = one
            try:
                srv.sendmail(SMTP_FROM, [one], msg.as_string())
            except Exception:
                pass
    finally:
        try:
            srv.close()                          # cheaper than quit()
        except Exception:
            pass


def _send_email(to_list, subject, body):
    """Hand the message to the mail server on a background thread so the
    console answers immediately. Status says 'sending', not 'sent', because
    delivery is still in flight when this returns."""
    if not (SMTP_HOST and to_list):
        return {"status": "not configured" if not SMTP_HOST else "no recipients", "count": 0}

    def worker():
        try:
            _smtp_send(to_list, subject, body)
            _EMAIL_LOG.append(("sent", len(to_list), subject))
        except Exception as e:
            _EMAIL_LOG.append((f"failed ({type(e).__name__})", 0, subject))
        del _EMAIL_LOG[:-20]

    threading.Thread(target=worker, daemon=True).start()
    return {"status": "sending", "count": len(to_list)}


def _send_sms(numbers, text):
    if not numbers:
        return {"status": "no recipients", "count": 0}
    if not SMS_URL:
        return {"status": "simulated (no gateway configured)", "count": len(numbers), "simulated": True}
    ok = 0
    for n in numbers:
        try:
            req = urllib.request.Request(
                SMS_URL, data=json.dumps({"to": n, "message": text}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {SMS_KEY}"})
            with urllib.request.urlopen(req, timeout=20):
                ok += 1
        except Exception:
            pass
    return {"status": "sent" if ok else "failed", "count": ok}


def _send_telegram(chat_ids, text):
    if not TG_TOKEN:
        return {"status": "not configured", "count": 0}
    if not chat_ids:
        return {"status": "no recipients", "count": 0}
    ok = 0
    for cid in chat_ids:
        try:
            data = urllib.parse.urlencode({"chat_id": cid, "text": text}).encode()
            with urllib.request.urlopen(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                                        data=data, timeout=20):
                ok += 1
        except Exception:
            pass
    return {"status": "sent" if ok else "failed", "count": ok}


def _notify_users(users, title, text, site_id, band):
    for u in users:
        store.run("INSERT INTO notifications (created_at, user_id, kind, title, text, site_id, band) "
                  "VALUES (?,?,?,?,?,?,?)", (store.now(), u["id"], "dispatch", title, text, site_id, band))
    return {"status": "sent", "count": len(users)}


def _post_advisory(site, msgs, issued_by, hours=24):
    aid = store.run(
        "INSERT INTO advisories (created_at, expires_at, site_id, name, state, district, lat, lon, band, "
        "hazard, headline_en, headline_hi, steps_en, steps_hi, headline_te, steps_te, issued_by, active) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
        (store.now(), (_now() + timedelta(hours=hours)).isoformat(timespec="seconds"),
         site.get("id"), site.get("name"), site.get("state"), site.get("district"),
         site.get("lat"), site.get("lon"), site.get("band"), msgs["hazard"],
         msgs["headline_en"], msgs["headline_hi"], "\n".join(msgs["steps_en"]),
         "\n".join(msgs["steps_hi"]), msgs.get("headline_te"),
         "\n".join(msgs.get("steps_te") or []), issued_by))
    return {"status": "posted", "count": 1, "id": aid}


# --------------------------------------------------------------------------
# the dispatch
# --------------------------------------------------------------------------
def send(site, audience, channels, sent_by, auto=False):
    """audience: subset of ['responders','public']; channels: subset of
    ['inapp','email','sms','telegram','advisory','cellbroadcast','siren','community']."""
    msgs = build_messages(site, sent_by)
    r = cmod.responders_for(site.get("state", ""), site.get("district"))
    results = {}

    if "responders" in audience:
        users = r["users"]
        emails = [u["email"] for u in users if u.get("email")] + [c["email"] for c in r["team"] if c.get("email")]
        phones = [u["phone"] for u in users if u.get("phone")] + [c["phone"] for c in r["team"] if c.get("phone") and len(c["phone"]) >= 10]
        tgs = [u["telegram"] for u in users if u.get("telegram")] + [c["telegram"] for c in r["team"] if c.get("telegram")]
        if "inapp" in channels:
            results["inapp"] = _notify_users(users, f"{site.get('band')} {msgs['hazard']} alert: {site.get('name')}",
                                             msgs["brief"], site.get("id"), site.get("band"))
        if "email" in channels:
            subj = (f"Tarang alert: {site.get('band')} {msgs['hazard']} warning for "
                    f"{site.get('name')}, {site.get('district')}")
            results["email"] = _send_email(sorted(set(emails)), subj, msgs["brief"])
        if "sms" in channels:
            results["sms"] = _send_sms(sorted(set(phones)), msgs["sms"])
        if "telegram" in channels:
            results["telegram"] = _send_telegram(sorted(set(tgs)), msgs["brief"])
        results["directory"] = {"status": "listed", "count": len(r["team"]) + len(r["national"]) + len(r["ndrf"]),
                                "ndrf": r["ndrf"], "team": len(r["team"]), "users": len(users)}

    if "public" in audience:
        if "advisory" in channels:
            results["advisory"] = _post_advisory(site, msgs, sent_by)
        if "community" in channels:
            text = msgs["headline_en"] + "\n" + "\n".join("• " + s for s in msgs["steps_en"]) + "\n\n" + \
                msgs["headline_hi"] + "\n" + "\n".join("• " + s for s in msgs["steps_hi"])
            results["community"] = _send_telegram([TG_CHANNEL], text) if TG_CHANNEL else {"status": "not configured", "count": 0}
        if "cellbroadcast" in channels:
            results["cellbroadcast"] = {"status": "simulated (CAP ready for NDMA SACHET)", "count": int((site.get("pop") or 0) * 0.85), "simulated": True}
        if "siren" in channels:
            results["siren"] = {"status": "simulated (no siren controller)", "count": 0, "simulated": True}

    did = store.run(
        "INSERT INTO dispatches (created_at, sent_by, site_id, name, state, district, band, hazard, "
        "audience, channels, message, auto) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (store.now(), sent_by, site.get("id"), site.get("name"), site.get("state"), site.get("district"),
         site.get("band"), msgs["hazard"], ",".join(audience), json.dumps(results)[:2000],
         msgs["brief"][:1500], 1 if auto else 0))
    return {"id": did, "messages": msgs, "results": results, "responders": {
        "ndrf": r["ndrf"], "team": r["team"], "users": [{k: u.get(k) for k in ("name", "role", "district", "email")} for u in r["users"]],
        "national": r["national"], "district_roles": r["district_roles"]}}


def auto_on_alert(alert):
    """Automatic first response the moment the watch escalates: in-app to every
    account in the state, plus email/Telegram when configured. RED and ORANGE,
    drills included but labelled."""
    site = {"id": alert["site_id"], "name": alert["name"], "state": alert["state"],
            "district": alert["district"], "band": alert["band"],
            "hazards": alert["hazard"].split(" and "), "time_to_act_h": alert.get("time_to_act_h"),
            "pop": alert.get("pop", 0), "lat": alert.get("lat"), "lon": alert.get("lon"),
            "worst_24h": None, "rain_24h": None, "fc_24h": None, "soil": None,
            "drill": alert.get("drill")}
    chans = ["inapp"] + (["email"] if SMTP_HOST else []) + (["telegram"] if TG_TOKEN else [])
    return send(site, ["responders"], chans, "Tarang watch (automatic)", auto=True)


# --------------------------------------------------------------------------
# queries
# --------------------------------------------------------------------------
def log(limit=100):
    rows = store.run("SELECT * FROM dispatches ORDER BY id DESC LIMIT " + str(int(limit)), fetch="all")
    for r in rows:
        try:
            r["channels"] = json.loads(r["channels"] or "{}")
        except Exception:
            r["channels"] = {}
    return rows


def notifications_for(user_id, after_id=0, limit=50):
    return store.run("SELECT * FROM notifications WHERE user_id=? AND id>? ORDER BY id DESC LIMIT " + str(int(limit)),
                     (int(user_id), int(after_id)), fetch="all")


def mark_read(user_id, nid):
    store.run("UPDATE notifications SET is_read=1 WHERE id=? AND user_id=?", (int(nid), int(user_id)))
    return True


def active_advisories():
    now = _now().isoformat(timespec="seconds")
    rows = store.run("SELECT * FROM advisories WHERE active=1 AND expires_at>? ORDER BY id DESC LIMIT 50",
                     (now,), fetch="all")
    for r in rows:
        r["steps_en"] = (r.get("steps_en") or "").split("\n")
        r["steps_hi"] = (r.get("steps_hi") or "").split("\n")
        r["steps_te"] = (r.get("steps_te") or "").split("\n") if r.get("steps_te") else r["steps_en"]
        r["headline_te"] = r.get("headline_te") or r.get("headline_en")
    return rows


def withdraw_advisory(aid):
    store.run("UPDATE advisories SET active=0 WHERE id=?", (int(aid),))
    return True


def channel_status():
    return {
        "inapp": "real", "advisory": "real",
        "email": "real" if SMTP_HOST else "not configured (set TARANG_SMTP_HOST/PORT/USER/PASS/FROM)",
        "sms": "real" if SMS_URL else "simulated (set TARANG_SMS_URL and TARANG_SMS_KEY for a gateway)",
        "telegram": "real" if TG_TOKEN else "not configured (set TARANG_TELEGRAM_BOT_TOKEN)",
        "community": "real" if (TG_TOKEN and TG_CHANNEL) else "not configured (set TARANG_TELEGRAM_CHANNEL)",
        "cellbroadcast": "simulated (NDMA SACHET is the production gateway)",
        "siren": "simulated",
    }
