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
    P("Flash flood and landslide early warning for Himalayan valleys",
      "subtitle"),
    Spacer(1, 6 * mm),
    rule(),
    P("Project explainer for Team Prahari", "h2"),
    P("Smart India Hackathon 2026, problem statement SIH26192. This document "
      "explains the whole project in plain language: the problem, the idea, "
      "how the software works, what every part of the code does, and how to "
      "run and demo it. No hydrology background is needed, and only basic "
      "coding knowledge is assumed."),
    Spacer(1, 4 * mm),
    P("Prototype for evaluation. Not an official government system.", "note"),
    PageBreak(),
]

# ------------------------------------------------------------------ 1
story += [
    P("1. The problem in one page", "h1"),
    P("In June 2013, a cloudburst above Kedarnath dropped about 325 mm of "
      "rain in a few hours. The rivers of the Mandakini valley rose faster "
      "than anyone could react, and around 5,700 people died. In August "
      "2026, a glacier collapse in the Trishuli valley in Nepal killed more "
      "than 700 people. The warning system there was tuned for monsoon "
      "floods, so it never fired."),
    P("Both disasters share the same gap. The rain or the burst happens high "
      "up in the mountains, and the water takes time to travel down the "
      "valley. That travel time is warning time. Today nobody computes it, "
      "so nobody uses it. A village 20 km downstream may have two hours "
      "before the flood arrives, but no one tells it."),
    P("Tarang closes that gap. Given rainfall over a valley, it computes, "
      "for every settlement, how much water is coming, how big the peak "
      "will be, and how many minutes remain before it arrives. It then "
      "turns that into a standard alert message ready for delivery through "
      "the national SACHET system to phones."),
    P("Why the name", "h2"),
    P("Tarang means wave. The system tracks the flood wave as it moves down "
      "the valley."),

    P("2. The big idea: physics, not guesswork", "h1"),
    P("Most student projects on this topic train a machine learning model "
      "on past flood data. That fails in the Himalayas for a simple reason: "
      "almost no Himalayan catchment has a flood record to train on. A "
      "model that needs history cannot protect a valley that has none."),
    P("Tarang instead uses textbook physics and published methods that "
      "engineers have used for decades. Every step is a formula that can be "
      "named and defended in front of judges. Because the model is "
      "physical, it works on any valley where an elevation map exists, "
      "which is essentially every valley on Earth."),
    P("The five steps, in plain words", "h2"),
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
      "severity thresholds and becomes a band: GREEN, YELLOW, ORANGE or "
      "RED, together with the lead time in minutes and a ready-made CAP "
      "alert message."),
    P("The whole computation for the entire valley runs in under one "
      "second, so the tool can be used interactively."),
]

# ------------------------------------------------------------------ 3
story += [
    P("3. What the app can do (the feature tour)", "h1"),
    P("The product looks like a small government software service. There is "
      "a public landing page, a login page for officials, and a console "
      "with five tabs. The interface works in English and Hindi, uses "
      "satellite and terrain maps that are cached locally so the demo "
      "works without internet, and everything below runs on one laptop."),
    table(
        ["Tab", "What it does", "What it proves to judges"],
        [
            ["Forecast",
             "Set a storm (how much rain, over how long, centred where) or "
             "pick a preset such as a 2013 style cloudburst. The valley map "
             "colours every settlement by alert band. Cards show peak flow, "
             "lead time and catchment details. Extra layers show evacuation "
             "routes with a feasibility verdict and the flooded area drawn "
             "on the map.",
             "The core engine: rainfall in, per-settlement warning out, in "
             "under a second."],
            ["Live Monitor",
             "A separate small program plays the role of field sensors and "
             "streams rain gauge, river stage and soil readings to the "
             "server. The console re-runs the model on every batch and "
             "escalates alerts automatically as the storm builds. A second "
             "button streams recent real NASA IMERG satellite rainfall "
             "instead of the simulator.",
             "This is a real-time system, exactly what the problem "
             "statement asks for, not a one-shot calculator."],
            ["Hindcast 2013",
             "Feeds the model the rainfall that actually fell on 16 and 17 "
             "June 2013 and shows the result side by side: raw satellite "
             "rainfall alone under-warns, but anchored to the recorded 325 "
             "mm the model reproduces the disaster with about 160 minutes "
             "of warning for Kedarnath.",
             "Honest validation against a known disaster. Nothing was "
             "tuned; only the rainfall input was corrected."],
            ["GLOF",
             "Simulates a glacial lake outburst flood: a lake bursting with "
             "no rain at all. A rainfall model shows GREEN everywhere; the "
             "burst is injected as a source of water and routed downstream, "
             "giving every downstream town a lead time.",
             "Covers the exact blind spot behind the 2026 Trishuli "
             "disaster."],
            ["History",
             "Every monitored event and every alert it issued is stored in "
             "a database (MySQL, with automatic fallback to SQLite) and can "
             "be reviewed later.",
             "Accountability. A real warning service must be able to show "
             "what it warned, for whom, and when."],
        ],
        [28 * mm, 82 * mm, 60 * mm]),
    Spacer(1, 3 * mm),
    P("Around the tabs there are supporting features: a CAP alert generator "
      "(the standard XML message format that NDMA SACHET delivers to "
      "phones), a simulated SMS and cell broadcast dispatch panel, and a "
      "one-click situation report PDF for a district officer."),
]

# ------------------------------------------------------------------ 4
story += [
    PageBreak(),
    P("4. How the software is built", "h1"),
    P("Three pieces talk to each other. Understanding this picture is "
      "enough to navigate the whole repository."),
    table(
        ["Piece", "Technology", "Role"],
        [
            ["Frontend",
             "React (JavaScript), built with Vite, maps drawn with Leaflet",
             "Everything seen in the browser: landing page, login, the five "
             "console tabs. It never computes anything itself; it calls the "
             "backend over HTTP and draws the answers."],
            ["Backend",
             "Python, Flask web server",
             "Receives requests such as POST /api/run with the storm "
             "parameters, calls the engine, and returns JSON. Also serves "
             "the built frontend files and the cached map tiles, so one "
             "server does everything."],
            ["Engine",
             "Plain Python and NumPy, no framework",
             "The physics described in section 2. It is precomputed once "
             "into a saved file (a pickle) so the server starts in under a "
             "second instead of rebuilding terrain analysis for 14 "
             "seconds."],
        ],
        [24 * mm, 52 * mm, 94 * mm]),
    Spacer(1, 3 * mm),
    P("The flow of one forecast", "h2"),
    P("Browser slider moves. React sends the storm as JSON to the Flask "
      "server. Flask hands it to the service layer, which asks the engine "
      "to run the five physics steps. The engine returns one record per "
      "settlement (band, peak flow, lead time, flood curve). Flask sends "
      "that back as JSON and React colours the map and cards. Total time: "
      "well under a second."),
    P("Data storage", "h2"),
    P("Completed live events and their alerts are written to MySQL. If "
      "MySQL is not running, the code falls back to SQLite, a database in "
      "a single file, so the app always works. The launcher detects this "
      "automatically at startup."),
    P("Data sources", "h2"),
    B("<b>NASA GPM IMERG.</b> Satellite rainfall for the whole planet, "
      "every half hour, free with an Earthdata account. Used for the 2013 "
      "hindcast and the live satellite mode."),
    B("<b>Open elevation data.</b> The terrain grid the engine reads."),
    B("<b>ISRO Bhuvan land use.</b> Land cover fractions (forest, "
      "agriculture, built-up and so on) anchor the runoff coefficients to "
      "real ground conditions. The interface is honest about which source "
      "is active at the bottom of the console."),
    B("<b>Map tiles.</b> Satellite imagery (EOX Sentinel-2 cloudless) and "
      "topographic tiles, downloaded once and cached on disk so the demo "
      "needs no internet."),
]

# ------------------------------------------------------------------ 5
story += [
    P("5. A map of the repository", "h1"),
    P("Repository: github.com/N9601/Tarang. The important paths, in the "
      "order a new reader should visit them:"),
    table(
        ["Path", "What lives there"],
        [
            ["run.py",
             "The one-command launcher. Checks the engine file exists, "
             "auto-detects MySQL or falls back to SQLite, starts the "
             "server, opens the browser."],
            ["tarang/",
             "All the Python that matters. engine.py ties the physics "
             "together; predict.py reads the terrain; hydrology.py holds "
             "the runoff formulas; routing.py moves floods downstream; "
             "live.py handles streamed telemetry; rainfall.py fetches NASA "
             "IMERG; glof.py, evacuate.py, inundate.py, cap.py, report.py "
             "and store.py each do what their names say; service.py is the "
             "single list of operations the web server exposes."],
            ["app/server.py",
             "The Flask server. Maps URLs such as /api/run to service.py "
             "functions and serves the frontend and map tiles."],
            ["web/",
             "The React frontend. web/src/pages holds the landing, login "
             "and console pages; web/src/components holds the five tab "
             "views and the map; web/src/i18n.jsx holds every English and "
             "Hindi string; web/dist is the built result the server "
             "serves."],
            ["sim/field_sim.py",
             "The standalone field-station simulator. A separate program "
             "that streams sensor batches to the server over HTTP, as the "
             "problem statement requires."],
            ["scripts/",
             "One-off helpers: precompute.py builds the engine file, "
             "fetch_tiles.py seeds the offline map cache, fetch_lulc.py "
             "pulls ISRO Bhuvan land cover."],
            ["data/",
             "The precomputed engine (engine_mandakini.pkl), the cached "
             "2013 rainfall, settlement list, elevation grid and map "
             "tiles."],
        ],
        [32 * mm, 138 * mm]),
]

# ------------------------------------------------------------------ 6
story += [
    PageBreak(),
    P("6. Running it", "h1"),
    P("Everything runs locally on one machine. Python 3 with NumPy and "
      "Flask is required; the frontend ships prebuilt, so Node is only "
      "needed when the interface itself is edited."),
    P("Start the app:", "h2"),
    P("python3 run.py", "mono"),
    P("The launcher prints which storage backend it picked, starts the "
      "server on port 8081 and opens http://127.0.0.1:8081 in the "
      "browser. Sign in with any details (the login is a prototype and "
      "stores nothing) or use the demo access button."),
    P("Stream the field simulator from a second terminal:", "h2"),
    P("python3 sim/field_sim.py", "mono"),
    P("Rebuild the frontend after editing anything in web/src:", "h2"),
    P("cd web &amp;&amp; npm install &amp;&amp; npm run build", "mono"),
    P("Rebuild the engine after changing terrain or hydrology code:", "h2"),
    P("python3 scripts/precompute.py", "mono"),

    P("7. Suggested demo script (about 6 minutes)", "h1"),
    B("Open the landing page, note the problem numbers, sign in. (30 s)"),
    B("Forecast tab: run the 2013 style cloudburst preset. Show the map "
      "turning red, pick Kedarnath, read out peak flow and lead time. "
      "Toggle evacuation routes and the flood extent layer. (90 s)"),
    B("Show the CAP message, the simulated dispatch panel and the "
      "situation report PDF. (45 s)"),
    B("Live Monitor: start the simulation, let alerts escalate on their "
      "own, point at the alert timeline. Mention the standalone simulator "
      "and the live satellite button. (90 s)"),
    B("Hindcast tab: run it, show the two cases, land the sentence: fed "
      "the real 2013 rainfall, the system would have warned Kedarnath "
      "about 160 minutes ahead. (60 s)"),
    B("GLOF tab: no rain, GREEN everywhere for a rain model, yet every "
      "downstream town gets a lead time. Connect it to Trishuli 2026. "
      "(45 s)"),
    B("History tab: show recorded events in MySQL. Close on the road to "
      "production: SACHET integration, IMD and CWC feeds, more valleys. "
      "(30 s)"),

    P("8. Honest limits (judges respect these)", "h1"),
    B("The physics is deliberately simplified: curve number runoff, unit "
      "hydrographs and travel-time routing, not full hydraulic "
      "simulation. Right method for a warning system, where speed and "
      "robustness beat precision."),
    B("Satellite rainfall alone smooths cloudbursts, so the design "
      "anchors it with gauges where they exist. The hindcast tab states "
      "this openly instead of hiding it."),
    B("Login, SMS dispatch and SACHET delivery are simulated. The CAP "
      "messages are real and standard, so production delivery is one "
      "integration, not a rebuild."),
    B("One valley (the Mandakini) is fully built out. Adding a valley "
      "means adding its elevation grid and settlement list and running "
      "precompute once."),
]

# ------------------------------------------------------------------ glossary
story += [
    P("9. Glossary", "h1"),
    table(
        ["Term", "Plain meaning"],
        [
            ["DEM", "Digital elevation model. A grid of ground heights, "
                    "like a photo where every pixel is an altitude."],
            ["Catchment", "All the land that drains to one point. Rain "
                          "anywhere in it eventually passes that point."],
            ["Runoff", "The part of rainfall that flows over the surface "
                       "instead of soaking in."],
            ["Curve number", "A 0 to 100 score of how much a surface "
                             "sheds water. Forest is low, concrete is "
                             "high."],
            ["Hydrograph", "A graph of river flow over time. A flood is a "
                           "hump on it."],
            ["Lead time", "Minutes between now and the flood peak "
                          "arriving. The whole point of the project."],
            ["Routing", "Moving a flood wave downstream in the model, "
                        "with the right delay."],
            ["GLOF", "Glacial lake outburst flood. A natural dam of ice "
                     "or rubble bursts and releases a lake at once."],
            ["IMERG", "NASA's global satellite rainfall product, updated "
                      "every half hour."],
            ["CAP", "Common Alerting Protocol. The standard XML format "
                    "for emergency alerts."],
            ["SACHET", "India's national alert delivery system, run by "
                       "NDMA. Sends CAP alerts to phones as cell "
                       "broadcasts."],
            ["Hindcast", "Running a model on a past event to check it "
                         "would have predicted what actually happened."],
            ["Pickle", "A Python object saved to a file so it can be "
                       "loaded back instantly."],
        ],
        [30 * mm, 140 * mm]),
    Spacer(1, 6 * mm),
    rule(),
    P("Team Prahari, SIH 2026, problem statement SIH26192. Prototype for "
      "evaluation. Not an official government system.", "note"),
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
