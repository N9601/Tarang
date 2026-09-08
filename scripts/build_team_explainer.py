"""
Build Tarang_Project_Explainer.pdf: a plain-language walkthrough of the whole
project for team members who know only the basics of coding.

    python3 scripts/build_team_explainer.py
"""
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (HRFlowable, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Tarang_Project_Explainer.pdf")

ACCENT = colors.HexColor("#14417d")
INK = colors.HexColor("#1c2733")
MUTED = colors.HexColor("#5a6b7c")
SOFT = colors.HexColor("#eef2f7")
LINE = colors.HexColor("#d7dee8")

S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=26,
                            leading=32, textColor=ACCENT),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=12,
                               leading=16, textColor=MUTED),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=15,
                         leading=20, textColor=ACCENT, spaceBefore=16,
                         spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5,
                         leading=15, textColor=INK, spaceBefore=10,
                         spaceAfter=3),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10.5,
                           leading=15.5, textColor=INK, alignment=TA_LEFT,
                           spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=10.5,
                             leading=15.5, textColor=INK, leftIndent=14,
                             bulletIndent=4, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9.5,
                           leading=13, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9.5,
                            leading=13, textColor=INK),
    "mono": ParagraphStyle("mono", fontName="Courier", fontSize=9.5,
                           leading=13.5, textColor=INK, backColor=SOFT,
                           borderPadding=6, spaceBefore=4, spaceAfter=8),
    "note": ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=9.5,
                           leading=13.5, textColor=MUTED, spaceAfter=6),
}


def P(text, style="body"):
    return Paragraph(text, S[style])


def B(text):
    return Paragraph(text, S["bullet"], bulletText="•")


def rule():
    return HRFlowable(width="100%", thickness=0.7, color=LINE,
                      spaceBefore=4, spaceAfter=10)


def table(headers, rows, widths):
    data = [[Paragraph(h, S["cellb"]) for h in headers]]
    for r in rows:
        data.append([Paragraph(c, S["cell"]) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SOFT),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


story = []

# ------------------------------------------------------------------ cover
story += [
    Spacer(1, 40 * mm),
    P("TARANG", "title"),
    P("Live flood and landslide early warning for India, with a physical "
      "valley model for minute-level lead times", "subtitle"),
    Spacer(1, 6 * mm),
    rule(),
    P("Project explainer for Team Prahari (revised edition)", "h2"),
    P("Smart India Hackathon 2026. This document explains the whole project "
      "in plain language: the problem, the idea, how the software works, what "
      "every part of the code does, how the risk numbers are computed, and "
      "how to run and demo it. No hydrology background is needed, and only "
      "basic coding knowledge is assumed."),
    Spacer(1, 4 * mm),
    P("Prototype for evaluation. Not an official government system.", "note"),
    PageBreak(),
]

# ------------------------------------------------------------------ 1
story += [
    P("1. The problem in one page", "h1"),
    P("In June 2013, a cloudburst above Kedarnath dropped about 325 mm of "
      "rain in a few hours. The rivers of the Mandakini valley rose faster "
      "than anyone could react, and around 5,700 people died. In July 2024, "
      "two villages in Wayanad were erased overnight by a landslide after "
      "570 mm of rain in two days; about 420 people died. In August 2026, a "
      "glacier collapse in the Trishuli valley in Nepal killed more than "
      "700 people. The warning system there was tuned for monsoon floods, "
      "so it never fired."),
    P("These disasters share the same gap. The rain or the burst happens "
      "somewhere specific, the danger builds over hours, and the water or "
      "the slope takes time to fail or to travel. That time is warning time. "
      "Today nobody computes it for the places that matter, so nobody uses "
      "it. A response team learns about the disaster from the news."),
    P("Tarang closes that gap at two scales. Across India, it watches live "
      "rainfall, soil moisture and earthquakes for every monitored location, "
      "scores each one for flood and landslide danger, tells the response "
      "team how many hours are left to act, and raises an alert the moment "
      "a place crosses into danger. For an instrumented valley, it goes "
      "further and computes, settlement by settlement, how much water is "
      "coming and in how many minutes."),
    P("Why the name", "h2"),
    P("Tarang means wave. The system tracks the flood wave, and the wave of "
      "risk across the country, as it moves."),

    P("2. The big idea: two layers, both physical", "h1"),
    P("Most student projects on this topic train a machine learning model "
      "on past flood data. That fails in the Himalayas for a simple reason: "
      "almost no Himalayan catchment has a flood record to train on. A "
      "model that needs history cannot protect a valley that has none."),
    P("Tarang instead uses published thresholds and textbook physics that "
      "engineers have used for decades. Every number on the console can be "
      "named and defended in front of judges, and in front of the officer "
      "who has to act on it."),
    P("Layer one: the national watch (wide and fast)", "h2"),
    P("A registry of 125 monitored locations covers every flood and "
      "landslide prone region of India: the Himalayan states, the North "
      "East, the Western Ghats, the Kosi and Brahmaputra plains, and the "
      "coastal cities. Every 15 minutes the server fetches, for all of them "
      "at once, hourly rainfall for the past three days and the next two, "
      "modelled soil moisture, and recent earthquakes. Each location is "
      "then scored and banded GREEN, YELLOW, ORANGE or RED, with a hazard "
      "type (flood, landslide or both) and a time to act. Any other place "
      "in India can be assessed on demand by typing its name."),
    P("Layer two: the valley model (deep and precise)", "h2"),
    B("<b>Read the mountain.</b> Start from a digital elevation model, "
      "which is just a grid of height values. From it, compute which way "
      "water flows from every cell, and therefore which area drains to "
      "each settlement. That area is called the catchment."),
    B("<b>Rain to runoff.</b> Not all rain becomes flood. Some soaks into "
      "the ground. The SCS Curve Number method, a standard from the US "
      "Soil Conservation Service, estimates how much of the rain runs off, "
      "adjusted for how wet the soil already is."),
    B("<b>Runoff to a flood curve.</b> The runoff does not arrive all at "
      "once. Using the time of concentration (how long water takes to "
      "cross the catchment) and a unit hydrograph (a standard flood shape), "
      "the model builds a curve of river flow over time."),
    B("<b>Route the valley.</b> Settlements sit along the same river, so a "
      "flood at an upstream village travels down to the next one with a "
      "delay. The model shifts each upstream flood downstream by its "
      "travel time and adds everything up."),
    B("<b>Alert.</b> The peak flow at each settlement is compared against "
      "severity thresholds and becomes a band, together with the lead time "
      "in minutes and a ready-made CAP alert message."),
    P("The whole valley computation runs in under one second, so the tool "
      "can be used interactively. It is built out for the Mandakini valley "
      "in Uttarakhand, the valley of Kedarnath."),
]

# ------------------------------------------------------------------ 3
story += [
    PageBreak(),
    P("3. What the product looks like (the feature tour)", "h1"),
    P("The product is a real website with a public front and a signed-in "
      "console. The interface works in English and Hindi, and the maps are "
      "cached locally so a demo survives bad internet."),
    P("The public site", "h2"),
    P("A landing page that anyone can open: what the system does, a live "
      "card with today's counts (locations RED and ORANGE, people in danger, "
      "locations monitored), a timeline of recent disasters from the live "
      "record, how the model works, the data sources, and a short FAQ. It "
      "shows counts only; the detail is behind sign-in."),
    P("Accounts", "h2"),
    P("Response team members create their own account (name, department "
      "email, password, role, organisation, state, district). Passwords "
      "are stored only as salted hashes and a session token protects the "
      "console. A demo access button exists for evaluators. Production "
      "would sit behind the government single sign-on; the session shape "
      "stays the same."),
    P("The console", "h2"),
    table(
        ["Page", "What it does", "What it proves to judges"],
        [
            ["Overview",
             "The situation at a glance: six indicator tiles (locations RED, "
             "ORANGE, people at risk, unacknowledged alerts, disasters on "
             "record, the user's own state), the highest risk locations "
             "right now, every state as a colour bar, recent alerts, recent "
             "disasters, and the list of data feeding the console.",
             "A control room view a duty officer can read in ten seconds."],
            ["National Watch",
             "The India map with every monitored location coloured by band, "
             "recent earthquakes as rings, and a ranked list. Filters by "
             "state and hazard. A search box assesses any place in India on "
             "demand. Clicking a location opens a card with every number "
             "behind its score, an hourly chart of observed and forecast "
             "rain, the disasters recorded within 30 km, a CAP alert draft, "
             "and a drill button that injects a synthetic storm.",
             "Live nationwide coverage with a defensible, explained score "
             "and a time to act for every place."],
            ["Alerts",
             "Every escalation the watch has raised, newest first, with "
             "acknowledge. New alerts also arrive as a toast in the corner, "
             "a browser notification, a tone, and a badge on the bell, "
             "within eight seconds of being raised.",
             "The system does not wait to be asked; it tells the team, and "
             "keeps an audit trail of who acknowledged what."],
            ["Disaster Records",
             "Every flood, flash flood, cloudburst, landslide and lake "
             "outburst disaster recorded in India since 2021, from live "
             "feeds merged with a curated catalogue. Map, year bars, filters "
             "by type, state, year and source, and a detail card with the "
             "source report and a button to assess that spot now.",
             "Memory. The system knows what happened before and uses it."],
            ["Valley Model",
             "The five original tabs for the Mandakini valley: Forecast "
             "(set a storm, see per settlement peak flow and lead time, "
             "evacuation routes and flooded area on the map), Live Monitor "
             "(streamed sensor readings from a separate simulator program, "
             "or real NASA satellite rainfall), 2013 Hindcast, Lake Burst "
             "(GLOF), and History.",
             "Minute level physics where sensors exist, validated against a "
             "known disaster."],
            ["Settings",
             "Profile, notification preferences (sound, only my state, RED "
             "only, browser notifications with a test button) and language.",
             "Polish that a real user expects."],
        ],
        [26 * mm, 88 * mm, 56 * mm]),
]

# ------------------------------------------------------------------ 4
story += [
    PageBreak(),
    P("4. How the risk is scored (plain words, no formulas)", "h1"),
    P("Judges will ask this. Here is the exact logic, in order."),
    P("Flood", "h2"),
    B("Take the worst 24 hour rainfall in the window from 24 hours ago to "
      "24 hours ahead (observed plus forecast)."),
    B("Scale it by terrain. Mountains flood at a fraction of the rain that "
      "plains tolerate, so mountain rain counts almost double, hills about "
      "1.4 times, cities 1.25 times, coasts 1.1 times."),
    B("Scale it by soil. If the ground is already saturated, add 20 "
      "percent; if it is dry, take 15 percent off."),
    B("Scale it by history. Each disaster recorded within 30 km in the "
      "last five years adds 5 percent, up to 25 percent."),
    B("Compare with the India Meteorological Department categories: 64.5 "
      "mm is heavy (YELLOW), 115.6 mm is very heavy (ORANGE), 204.5 mm is "
      "extremely heavy (RED)."),
    P("Landslide (slope prone locations only)", "h2"),
    B("Use the Caine threshold, a published curve that says how much rain "
      "over how many hours triggers slope failure. Check every duration "
      "from 1 to 72 hours and keep the worst ratio."),
    B("Add 15 percent if more than 100 mm fell in the last three days, "
      "adjust for soil, history and slope steepness, and add 30 percent if "
      "a magnitude 4.5 or larger earthquake struck within 150 km in the "
      "last three days."),
    B("A ratio of 0.6 is YELLOW, 1.0 is ORANGE, 1.5 is RED."),
    P("Time to act", "h2"),
    P("Walk the forecast forward hour by hour and report the first hour at "
      "which the location would cross into ORANGE. Zero means the threshold "
      "is already exceeded. If no crossing happens within 48 hours, the "
      "card says so. This single number is the point of the product."),
    P("Alerts", "h2"),
    P("When a location's band rises to ORANGE or RED compared with the last "
      "check, an alert is written to the database and every signed in user "
      "is notified. Drills are alerts too, clearly labelled DRILL."),

    P("5. How the software is built", "h1"),
    table(
        ["Piece", "Technology", "Role"],
        [
            ["Frontend",
             "React (JavaScript), built with Vite, maps drawn with Leaflet, "
             "no UI framework",
             "Everything seen in the browser: public site, sign up and sign "
             "in, the console pages. It computes nothing itself; it calls "
             "the backend and draws the answers."],
            ["Backend",
             "Python, Flask web server",
             "Serves the API, the built frontend and the cached map tiles. "
             "Checks the session token on protected routes."],
            ["National watch",
             "Python (national.py, records.py)",
             "Background threads fetch the live feeds, score every location, "
             "raise alerts, and merge disaster records. Results are cached "
             "to disk so the console still shows the last picture offline."],
            ["Valley engine",
             "Plain Python and NumPy",
             "The physics of section 2, precomputed once into a saved file "
             "so the server starts in under a second."],
            ["Storage",
             "MySQL, with automatic fallback to SQLite",
             "Users, sessions, national alerts, and the valley event audit "
             "trail. The launcher detects which database is available."],
        ],
        [26 * mm, 50 * mm, 94 * mm]),
    Spacer(1, 3 * mm),
    P("Data sources (all free, no keys, all live)", "h2"),
    table(
        ["Source", "What it gives", "Refresh"],
        [
            ["Open-Meteo", "Hourly rainfall for the past 3 days and next 2, plus "
             "modelled soil moisture, for all 125 locations in one call, and "
             "for any searched place.", "15 minutes"],
            ["USGS earthquake feed", "Shocks of magnitude 4.5 and above in "
             "the last three days.", "15 minutes"],
            ["GDACS", "Flood events in India since 2021 with coordinates, "
             "dates and alert level (about 70 events).", "4 times a day"],
            ["NASA EONET", "Flood and landslide events with point geometry.",
             "4 times a day"],
            ["Curated catalogue", "The 41 major landslides, cloudbursts, lake "
             "bursts and floods of 2021 to 2026 that the feeds miss, with "
             "death tolls. Kept in the repository as a JSON file.",
             "Edited by hand"],
            ["NASA GPM IMERG", "Satellite rainfall every 30 minutes; the 2013 "
             "hindcast and the valley Live Monitor's satellite mode. Needs "
             "an Earthdata login on the machine.", "On demand"],
            ["Elevation model, ISRO Bhuvan", "Terrain for the valley engine; "
             "Bhuvan land cover anchors runoff coefficients once fetched with "
             "a token.", "Static"],
        ],
        [36 * mm, 104 * mm, 30 * mm]),
]

# ------------------------------------------------------------------ 6
story += [
    PageBreak(),
    P("6. A map of the repository", "h1"),
    P("Repository: github.com/N9601/Tarang. The important paths, in the "
      "order a new reader should visit them:"),
    table(
        ["Path", "What lives there"],
        [
            ["run.py",
             "The one command launcher. Checks the engine file exists, "
             "auto-detects MySQL or falls back to SQLite, starts the "
             "server, opens the browser."],
            ["tarang/national.py",
             "The national watch: site registry loading, Open-Meteo and "
             "USGS fetches, the scoring described in section 4, time to "
             "act, alerts, drills, and the any-place lookup."],
            ["tarang/records.py",
             "Disaster records: GDACS and EONET fetches, merge with the "
             "curated catalogue, dedupe, nearby lookup used by the scoring."],
            ["tarang/users.py, tarang/store.py",
             "Accounts and sessions (hashed passwords), and every database "
             "table, written once in plain SQL that both MySQL and SQLite "
             "accept."],
            ["tarang/ (engine)",
             "engine.py ties the valley physics together; predict.py reads "
             "the terrain; hydrology.py holds the runoff formulas; "
             "routing.py moves floods downstream; live.py handles streamed "
             "telemetry; rainfall.py fetches NASA IMERG; glof.py, "
             "evacuate.py, inundate.py, cap.py and report.py do what their "
             "names say; service.py is the single list of operations the "
             "web server exposes."],
            ["app/server.py",
             "The Flask server: maps URLs such as /api/national to "
             "service.py functions, guards protected routes, serves the "
             "frontend and map tiles."],
            ["web/src/",
             "The React frontend. pages/ holds Landing, Login, Signup and "
             "Dashboard (the console shell); components/ holds every view "
             "(OverviewView, NationalView, AlertsView, RecordsView, "
             "SettingsView, the valley tabs, IndiaMap, ValleyMap, charts, "
             "Icons); i18n.jsx holds every English and Hindi string; "
             "useAlerts.js polls for alerts and shows notifications."],
            ["web/dist/",
             "The built frontend the server serves. Rebuild it after any "
             "change under web/src, or the change will not appear."],
            ["data/",
             "india_sites.json (the 125 monitored locations), "
             "india_disasters_seed.json (the curated catalogue), the "
             "precomputed valley engine, the cached 2013 rainfall, "
             "settlement list, elevation grid and map tiles."],
            ["sim/field_sim.py",
             "The standalone field station simulator that streams sensor "
             "batches to the valley Live Monitor over HTTP."],
            ["scripts/",
             "One-off helpers: precompute.py builds the engine file, "
             "fetch_tiles.py seeds the offline map cache, fetch_lulc.py "
             "pulls ISRO Bhuvan land cover, build_team_explainer.py makes "
             "this document."],
        ],
        [40 * mm, 130 * mm]),
]

# ------------------------------------------------------------------ 7
story += [
    PageBreak(),
    P("7. Running it", "h1"),
    P("Everything runs locally on one machine. Python 3 with NumPy, Flask, "
      "Pillow and reportlab is required; pymysql only if MySQL is wanted. "
      "The frontend ships prebuilt, so Node is only needed when the "
      "interface itself is edited. Internet is needed for the live feeds "
      "and the first load of map tiles."),
    P("Start the app:", "h2"),
    P("python3 run.py", "mono"),
    P("The launcher prints which storage backend it picked, starts the "
      "server on port 8081 and opens http://127.0.0.1:8081 in the browser. "
      "Create an account, or use the demo access button."),
    P("Stream the valley field simulator from a second terminal:", "h2"),
    P("python3 sim/field_sim.py", "mono"),
    P("Rebuild the frontend after editing anything in web/src:", "h2"),
    P("cd web &amp;&amp; npm install &amp;&amp; npm run build", "mono"),
    P("Rebuild the valley engine after changing terrain or hydrology code:", "h2"),
    P("python3 scripts/precompute.py", "mono"),
    P("Regenerate this document:", "h2"),
    P("python3 scripts/build_team_explainer.py", "mono"),

    P("8. Suggested demo script (about 7 minutes)", "h1"),
    B("Open the public site. Point at the live card: real counts, updated "
      "minutes ago. Scroll to the disaster timeline. Sign in. (45 s)"),
    B("Overview: read the tiles aloud. Which state is worst right now, and "
      "why. (30 s)"),
    B("National Watch: click the top ranked location. Walk the card: rain "
      "so far, rain coming, soil, the disasters recorded nearby, the time "
      "to act. Toggle Past events on the map. (90 s)"),
    B("Type any town into the search box and assess it live. (30 s)"),
    B("Run a drill on a location. Within seconds the toast, the tone and "
      "the badge appear. Open the Alerts page and acknowledge it. Clear the "
      "drill. (60 s)"),
    B("Disaster Records: click a year bar, filter to landslides, open "
      "Wayanad 2024, press Assess this place now. (45 s)"),
    B("Valley Model, Forecast tab: run the 2013 style cloudburst preset, "
      "show the map turning red, evacuation routes and flood extent, then "
      "the CAP message and the situation report PDF. (75 s)"),
    B("Hindcast tab: land the sentence: fed the real 2013 rainfall, the "
      "system would have warned Kedarnath about 160 minutes ahead. Lake "
      "Burst tab: no rain, yet every downstream town gets a lead time; "
      "connect it to Trishuli 2026. (60 s)"),
    B("Close on the road to production: SACHET delivery, IMD and CWC "
      "feeds, government single sign-on, more instrumented valleys. (30 s)"),

    P("9. Honest limits (judges respect these)", "h1"),
    B("The national watch is threshold based triage, not a hydraulic "
      "simulation. That is the right tool for wide, fast coverage; the "
      "valley model is where the physics goes deep."),
    B("Forecast rainfall comes from global weather models through "
      "Open-Meteo, which can miss a cloudburst. Observed rain and soil "
      "moisture partly compensate, and gauges would do better where they "
      "exist. The design accepts a gauge feed through the same ingest path "
      "the simulator uses."),
    B("The automated record feeds carry floods well and landslides poorly; "
      "landslides come from the curated catalogue, which is maintained by "
      "hand."),
    B("Login is real but simple; SMS dispatch and SACHET delivery are "
      "simulated and labelled. The CAP messages are real and standard, so "
      "production delivery is one integration, not a rebuild."),
    B("One valley (the Mandakini) is fully built out. Adding a valley means "
      "adding its elevation grid and settlement list and running precompute "
      "once."),
]

# ------------------------------------------------------------------ glossary
story += [
    P("10. Glossary", "h1"),
    table(
        ["Term", "Plain meaning"],
        [
            ["Band", "The severity colour: GREEN, YELLOW, ORANGE, RED."],
            ["Time to act", "Hours until a location crosses into ORANGE, "
                            "or zero if it already has. The product's key "
                            "number."],
            ["Propensity / history factor", "How much a place's past "
                                            "disasters ease its thresholds."],
            ["DEM", "Digital elevation model. A grid of ground heights."],
            ["Catchment", "All the land that drains to one point."],
            ["Runoff", "The part of rainfall that flows over the surface "
                       "instead of soaking in."],
            ["Curve number", "A 0 to 100 score of how much a surface sheds "
                             "water. Forest is low, concrete is high."],
            ["Hydrograph", "A graph of river flow over time. A flood is a "
                           "hump on it."],
            ["Lead time", "Minutes between now and the flood peak arriving "
                          "at a settlement (valley model)."],
            ["Routing", "Moving a flood wave downstream in the model, with "
                        "the right delay."],
            ["GLOF", "Glacial lake outburst flood. A natural dam of ice or "
                     "rubble bursts and releases a lake at once."],
            ["Caine threshold", "A published rain intensity and duration "
                                "curve above which slopes tend to fail."],
            ["IMD categories", "India Meteorological Department bands for "
                               "24 hour rain: heavy, very heavy, extremely "
                               "heavy."],
            ["Open-Meteo", "A free weather API built on national weather "
                           "models; the watch's rainfall and soil source."],
            ["GDACS", "Global Disaster Alert and Coordination System, an "
                      "EU and UN feed of disaster events."],
            ["EONET", "NASA's Earth Observatory Natural Event Tracker."],
            ["IMERG", "NASA's global satellite rainfall product, every "
                      "half hour."],
            ["CAP", "Common Alerting Protocol. The standard XML format for "
                    "emergency alerts."],
            ["SACHET", "India's national alert delivery system, run by "
                       "NDMA. Sends CAP alerts to phones."],
            ["Hindcast", "Running a model on a past event to check it would "
                         "have predicted what actually happened."],
            ["Drill", "A synthetic storm injected on purpose to demonstrate "
                      "the alert path. Always labelled."],
            ["Pickle", "A Python object saved to a file so it can be loaded "
                       "back instantly."],
        ],
        [40 * mm, 130 * mm]),
    Spacer(1, 6 * mm),
    rule(),
    P("Team Prahari, SIH 2026. Prototype for evaluation. Not an official "
      "government system.", "note"),
]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, 12 * mm, "Tarang project explainer")
    canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4,
                        leftMargin=20 * mm, rightMargin=20 * mm,
                        topMargin=18 * mm, bottomMargin=20 * mm,
                        title="Tarang project explainer",
                        author="Team Prahari")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Wrote {OUT}")
