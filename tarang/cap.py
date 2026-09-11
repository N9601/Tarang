"""
CAP alert generation.

CAP (Common Alerting Protocol, OASIS 1.2) is the standard format Indian alerting
runs on: NDMA's SACHET platform, IMD, and the cell-broadcast system all speak
it. So the honest "last mile" for Tarang is not a parallel siren network - it is
to emit a valid CAP message that SACHET can carry. Deployment then becomes one
authenticated POST to SACHET, not a new distribution channel.

This turns a settlement's forecast into that message. It is the real format, not
a mock-up: a valid CAP 1.2 <alert> with an <info> block and a targeted <area>.
"""
import datetime as dt
import hashlib
from xml.sax.saxutils import escape

# Tarang band -> CAP severity / urgency / certainty and a colour code.
_BANDS = {
    "RED":    ("Extreme",  "Immediate", "Likely",   "Take shelter on high ground now"),
    "ORANGE": ("Severe",   "Expected",  "Likely",   "Prepare to move to higher ground"),
    "YELLOW": ("Moderate", "Expected",  "Possible", "Stay alert, avoid the riverbank"),
    "GREEN":  ("Minor",    "Future",    "Unlikely", "No action needed"),
}


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _iso(t):
    # CAP wants an offset; use IST (+05:30), India's civil time. Convert rather
    # than relabel, so a server clock in UTC (or anywhere else) stays correct.
    if t.tzinfo is None:
        t = t.astimezone()                     # naive means local wall time
    return t.astimezone(IST).isoformat(timespec="seconds")


def build_cap(name, lat, lon, population, warning, scenario_label,
              sent=None, sender="tarang@prahari.sih", radius_km=5.0):
    """Build a CAP 1.2 alert XML string for one settlement warning.

    `warning` is the per-settlement dict from the engine (alert band, peak
    discharge, lead time, message).
    """
    band = warning.get("alert", "GREEN")
    severity, urgency, certainty, instruction = _BANDS.get(band, _BANDS["GREEN"])
    sent = sent or dt.datetime.now(IST)
    lead = float(warning.get("lead_time_min", 0))
    expires = sent + dt.timedelta(hours=6)

    # A stable-ish identifier: sender + settlement + timestamp.
    raw = f"{sender}:{name}:{_iso(sent)}"
    ident = "TARANG-" + hashlib.sha1(raw.encode()).hexdigest()[:12].upper()

    peak = warning.get("peak_discharge_m3s", 0)
    headline = (f"{band} flash-flood alert for {name}: "
                f"peak ~{peak:.0f} m3/s in ~{lead:.0f} min")
    description = (
        f"Tarang forecasts a {severity.lower()} flash flood at {name}. "
        f"Estimated peak discharge {peak:.0f} m3/s, arriving in about "
        f"{lead:.0f} minutes. Scenario: {scenario_label}. "
        f"Population at risk approximately {population}.")

    x = escape
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>{ident}</identifier>
  <sender>{x(sender)}</sender>
  <sent>{_iso(sent)}</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <scope>Public</scope>
  <info>
    <language>en-IN</language>
    <category>Met</category>
    <event>Flash Flood</event>
    <urgency>{urgency}</urgency>
    <severity>{severity}</severity>
    <certainty>{certainty}</certainty>
    <effective>{_iso(sent)}</effective>
    <expires>{_iso(expires)}</expires>
    <senderName>Tarang / Team Prahari (SIH26192)</senderName>
    <headline>{x(headline)}</headline>
    <description>{x(description)}</description>
    <instruction>{x(instruction)}.</instruction>
    <parameter>
      <valueName>peak_discharge_m3s</valueName>
      <value>{peak:.0f}</value>
    </parameter>
    <parameter>
      <valueName>lead_time_min</valueName>
      <value>{lead:.0f}</value>
    </parameter>
    <area>
      <areaDesc>{x(name)} and downstream settlements</areaDesc>
      <circle>{lat:.4f},{lon:.4f} {radius_km:.0f}</circle>
    </area>
  </info>
</alert>
"""


if __name__ == "__main__":
    demo = {"alert": "RED", "peak_discharge_m3s": 1100.0, "lead_time_min": 160.0}
    print(build_cap("Kedarnath", 30.7346, 79.0669, 600, demo,
                    "325 mm / 360 min at Kedarnath, soil 80%"))
