"""
Build the Tarang team brief as a PDF.

Impersonal voice throughout: no second-person address. Writes Tarang_Team_Brief.pdf
into the project root.
"""
import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
    KeepTogether,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Tarang_Team_Brief.pdf")

INK = colors.HexColor("#1c2430")
DIM = colors.HexColor("#55606f")
ACCENT = colors.HexColor("#1f6feb")
RED = colors.HexColor("#c0392b")
LINE = colors.HexColor("#d6dbe2")
PANEL = colors.HexColor("#f4f6f9")
CODEBG = colors.HexColor("#0f1420")

ss = getSampleStyleSheet()


def st(name, **kw):
    return ParagraphStyle(name, parent=ss["Normal"], **kw)


s_title = st("t", fontName="Helvetica-Bold", fontSize=24, leading=27, textColor=INK)
s_sub = st("sub", fontName="Helvetica", fontSize=10.5, leading=15, textColor=DIM)
s_h1 = st("h1", fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=INK,
          spaceBefore=16, spaceAfter=5)
s_h2 = st("h2", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=ACCENT,
          spaceBefore=9, spaceAfter=2)
s_body = st("b", fontName="Helvetica", fontSize=10, leading=15, textColor=INK,
            spaceAfter=6)
s_lead = st("lead", fontName="Helvetica-Oblique", fontSize=11.5, leading=17,
            textColor=INK, leftIndent=10, spaceAfter=6)
s_bullet = st("bul", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK,
              leftIndent=13, bulletIndent=2, spaceAfter=2)
s_code = st("code", fontName="Courier", fontSize=8.6, leading=12.5,
            textColor=colors.HexColor("#dbe4f0"))
s_cell = st("cell", fontName="Helvetica", fontSize=9, leading=12.5, textColor=INK)
s_cellb = st("cellb", fontName="Helvetica-Bold", fontSize=9, leading=12.5, textColor=INK)


def hr(c=LINE, w=0.8, sb=2, sa=8):
    return HRFlowable(width="100%", thickness=w, color=c, spaceBefore=sb, spaceAfter=sa)


def bullets(items):
    return [Paragraph(t, s_bullet, bulletText="•") for t in items]


def code_block(lines):
    txt = "<br/>".join(l.replace(" ", "&nbsp;") for l in lines)
    p = Paragraph(txt, s_code)
    t = Table([[p]], colWidths=[165 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODEBG),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]))
    return t


def kv_table(rows, widths):
    data = []
    for r in rows:
        data.append([Paragraph(c, s_cellb if i == 0 else s_cell)
                     for i, c in enumerate(r)])
    t = Table(data, colWidths=widths)
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def build():
    doc = SimpleDocTemplate(OUT, pagesize=A4,
                            leftMargin=22 * mm, rightMargin=22 * mm,
                            topMargin=18 * mm, bottomMargin=16 * mm,
                            title="Tarang - Team Brief", author="Team Prahari")
    E = []
    A = E.append

    # ---- header
    A(Paragraph("TARANG", s_title))
    A(Paragraph("Flash-flood and landslide early warning for Himalayan "
                "catchments &nbsp;&middot;&nbsp; SIH26192 &nbsp;&middot;&nbsp; "
                "Team Prahari &nbsp;&middot;&nbsp; github.com/N9601/Tarang", s_sub))
    A(hr(INK, 1.2, 6, 4))
    A(Paragraph("A single reference to understand the project, run it, and "
                "present it. Deeper detail lives in the linked documents.", s_sub))

    # ---- 1 one-liner
    A(Paragraph("1. The core idea", s_h1))
    A(Paragraph("Himalayan flash floods are not a forecasting problem. They are "
                "a <b>lead-time problem</b>. The rain is measured; what is missing "
                "is the step that turns that rain into “how much water is "
                "coming to this village, and in how many minutes.” Tarang is "
                "that missing step.", s_lead))

    # ---- 2 problem
    A(Paragraph("2. Why it matters", s_h1))
    for b in bullets([
        "<b>2013 Kedarnath:</b> about 5,700 dead. The rain was measured. The gap "
        "was the hours between measurement and the people in the valley.",
        "<b>2026 Trishuli (Nepal):</b> a glacier collapse, 700+ dead, and a joint "
        "early-warning system that never fired because it was tuned only for "
        "monsoon floods.",
    ]):
        A(b)
    A(Spacer(1, 3))
    A(Paragraph("Both were failures of the last step, not of measurement. That is "
                "the gap Tarang addresses.", s_body))

    # ---- 3 what it does
    A(Paragraph("3. What Tarang does", s_h1))
    A(Paragraph("Given rainfall over a mountain valley, Tarang returns, for each "
                "settlement:", s_body))
    for b in bullets([
        "<b>peak discharge</b> - how big the flood is (m³/s),",
        "<b>lead time</b> - minutes until the peak arrives,",
        "<b>a colour-coded alert</b> - RED / ORANGE / YELLOW / GREEN,",
        "<b>landslide risk</b> for the slopes above the settlement.",
    ]):
        A(b)
    A(Spacer(1, 3))
    A(Paragraph("It models the terrain physically rather than pattern-matching "
                "past floods. That is the key strength: it works on valleys with "
                "no flood record, which is almost all of them.", s_body))

    # ---- 4 how it works
    A(Paragraph("4. How it works, in five steps", s_h1))
    for b in bullets([
        "<b>Read the mountain.</b> From an elevation map, fix sensor pits so water "
        "can flow and work out where every drop drains - giving each village "
        "its catchment.",
        "<b>Rain to runoff.</b> Not all rain becomes flood, and wet soil floods "
        "more than dry. The SCS Curve Number method, adjusted for how wet the "
        "ground already is.",
        "<b>Runoff to a flood curve.</b> Convert to a discharge-over-time curve "
        "(rise, peak, fall) using Kirpich time of concentration and a unit "
        "hydrograph.",
        "<b>Route down the valley.</b> A town floods from everyone’s upstream "
        "rain, not just its own; the water is routed down the channel network with "
        "travel-time delays.",
        "<b>Band and alert.</b> Turn the peak into a severity colour and a lead "
        "time.",
    ]):
        A(b)
    A(Spacer(1, 3))
    A(Paragraph("Every step is a published, citable method - no black box. A "
                "hydrologist can audit it.", s_body))

    # ---- 5 the two proofs
    A(Paragraph("5. The two proofs", s_h1))
    A(Paragraph("Proof 1 - reproducing the 2013 Kedarnath disaster "
                "(run hindcast.py)", s_h2))
    for b in bullets([
        "<b>Raw satellite rain gives GREEN.</b> Stated openly: satellite data "
        "(GPM IMERG) smooths the cloudburst, so satellite alone under-warns.",
        "<b>Gauge-anchored (the recorded 325 mm) gives Kedarnath RED, 1,100 "
        "m³/s, 160 minutes lead; Gaurikund RED; Sonprayag ORANGE.</b> The "
        "disaster is reproduced with about 2.5 hours of warning - with no "
        "threshold changed, only the rainfall corrected to the ground truth.",
    ]):
        A(b)
    A(Paragraph("Proof 2 - catching a flood a rainfall model cannot "
                "(run glof.py)", s_h2))
    A(Paragraph("A glacial-lake burst produces no rain, so a rainfall model reports "
                "GREEN. The source-term trigger catches it:", s_body))
    A(kv_table([
        ["Settlement", "Alert", "Lead time"],
        ["Kedarnath (at the source)", "RED", "0 min - the source cannot be saved"],
        ["Gaurikund", "ORANGE", "20 min"],
        ["Sonprayag", "YELLOW", "31 min"],
        ["Rudraprayag", "GREEN", "226 min (3.7 hours)"],
    ], [58 * mm, 30 * mm, 77 * mm]))
    A(Spacer(1, 5))
    A(Paragraph("This is the lesson of both 2013 and Trishuli 2026: the source "
                "gets no warning, but every town downstream gets time - time "
                "that, both times, went unused because nothing watched the source.",
                s_body))
    A(Paragraph("The honest framing: Tarang reproduces the rainfall flood, admits "
                "satellite alone under-warns, and separately catches the lake-burst "
                "flood. One model is not claimed to do everything - and that "
                "honesty is a strength.", s_body))

    # ---- 6 built vs future
    A(Paragraph("6. Built versus future", s_h1))
    A(Paragraph("Built and working, on real data", s_h2))
    for b in bullets([
        "The full physical engine (terrain, hydrology, valley routing, landslide "
        "risk).",
        "Live NASA satellite rainfall ingestion (GPM IMERG).",
        "The 2013 hindcast and calibration.",
        "The glacial-lake-burst (GLOF) trigger.",
        "A web dashboard: storm controls, a valley map with the flood wave "
        "animated downstream, per-settlement cards, and discharge graphs.",
        "CAP alert generation - the standard message NDMA’s SACHET "
        "system broadcasts.",
    ]):
        A(b)
    A(Paragraph("Deliberately future (maturity, not a gap)", s_h2))
    for b in bullets([
        "Real-time IMD feeds, CWC gauges, GSI landslide maps - these need "
        "government data-sharing; the prototype runs on free open data instead.",
        "Actual alert sending via SACHET - the message is generated; "
        "deployment is one authenticated API call.",
        "Physical LoRa sensors - costed and described, not built for the demo.",
    ]):
        A(b)

    # ---- 7 run it
    A(Paragraph("7. How to run it", s_h1))
    A(Paragraph("Everything runs on a laptop, inside the WSL Ubuntu environment:",
                s_body))
    A(code_block([
        "cd /mnt/c/Users/Owner/Documents/Projects/SIH2026/tarang",
        "",
        "python3 app/server.py          # dashboard at http://127.0.0.1:8081",
        "",
        "cd tarang",
        "python3 hindcast.py            # the 2013 reproduction (Proof 1)",
        "python3 glof.py                # the lake-burst trigger (Proof 2)",
        "python3 engine.py              # a quick scenario",
    ]))
    A(Spacer(1, 4))
    A(Paragraph("The 2013 rainfall is cached in the repository, so the hindcast "
                "runs offline with no login. Live rainfall needs a free NASA "
                "Earthdata login in ~/.netrc.", s_body))

    # ---- 8 demo script
    A(Paragraph("8. Three-minute demo script", s_h1))
    for b in bullets([
        "<b>(20s) Hook.</b> “5,700 died at Kedarnath in 2013; 700 in Nepal "
        "last month. The rain was measured both times. The gap was the last step "
        "- warning the village. That is what this is.”",
        "<b>(40s) Dashboard.</b> Set a storm on Kedarnath, run it. “In 270 "
        "milliseconds: Kedarnath RED, and here is the flood wave moving down the "
        "valley.” Press Play wave.",
        "<b>(50s) Proof 1.</b> Run hindcast.py. “Fed the real 2013 rain, "
        "Tarang raises a RED alert for Kedarnath with 160 minutes of warning - "
        "and it is honest that raw satellite data under-warns, and shows why.”",
        "<b>(40s) Proof 2.</b> Run glof.py. “The 2013 lake-burst - no "
        "rain, so a rainfall model sees nothing. Tarang catches it and gives "
        "downstream towns up to 3.7 hours. The same failure that killed 700 in "
        "Nepal last month.”",
        "<b>(20s) Last mile.</b> Show the CAP alert. “This is the exact "
        "message NDMA’s SACHET already broadcasts to phones. Deployment is "
        "one API call, not a new siren network.”",
        "<b>(10s) Close.</b> “Free open data, a physical model, works on "
        "ungauged valleys. Ready to pilot with the Uttarakhand disaster "
        "authority.”",
    ]):
        A(b)

    # ---- 9 judge Q&A
    A(Paragraph("9. Likely questions, and answers", s_h1))
    A(kv_table([
        ["Question", "Answer"],
        ["Isn’t this just a rain threshold?",
         "No - it routes water down the valley, so downstream towns are "
         "warned about upstream rain. A lumped model called a town GREEN while "
         "1,000 m³/s was inbound; routing fixed it."],
        ["Satellite rain is inaccurate in the Himalaya.",
         "Correct, and stated openly - that is Proof 1’s point. Anchored "
         "to the gauge ground truth."],
        ["How is it calibrated without gauges?",
         "The 2013 hindcast against a known outcome, plus a low-cost sensor tier "
         "for spot checks. Methods are published, not fitted."],
        ["How do people get the alert?",
         "CAP to NDMA SACHET, which already reaches phones. The standard message "
         "is generated; the pipe is not rebuilt."],
        ["Does it work outside Kedarnath?",
         "Yes - it is physical, so any valley with an elevation map. "
         "Kedarnath is the demo because the outcome is known."],
    ], [55 * mm, 110 * mm]))

    # ---- 10 file map
    A(Paragraph("10. What is in the repository", s_h1))
    A(code_block([
        "tarang/          the engine (pure logic, no web)",
        "  terrain.py     elevation -> flow -> catchments",
        "  hydrology.py   rain -> runoff -> flood curve -> landslide risk",
        "  routing.py     route the flood down the valley network",
        "  predict.py     the valley and its settlements",
        "  engine.py      one entry point: Engine().run(Scenario(...))",
        "  rainfall.py    live NASA GPM IMERG satellite rainfall",
        "  hindcast.py    the 2013 Kedarnath reproduction   (Proof 1)",
        "  glof.py        the glacial-lake-burst trigger     (Proof 2)",
        "  cap.py         the SACHET-ready alert message",
        "data/            real Mandakini DEM, settlements, cached 2013 rain",
        "app/server.py    the web backend (Flask)",
        "app/static/      the dashboard",
        "docs/            PRD.md, PRD-UI.md, RESOURCES.md, hindcast_2013.md",
        "SUBMISSION.md    the SIH idea-submission draft",
    ]))

    # ---- 11 split the presentation
    A(Paragraph("11. Splitting the presentation", s_h1))
    A(Paragraph("Each presenter owns a piece; everyone can give the core idea in "
                "section 1.", s_body))
    for b in bullets([
        "<b>Person A - problem and pitch:</b> sections 1, 2, and the demo hook.",
        "<b>Person B - how it works:</b> sections 3 and 4, and the map demo.",
        "<b>Person C - the proofs:</b> section 5, running hindcast.py and "
        "glof.py live.",
        "<b>Person D - last mile and future:</b> the CAP alert, SACHET, the "
        "deployment plan, and the questions in section 9.",
    ]):
        A(b)

    doc.build(E)
    print(f"Wrote {OUT} ({os.path.getsize(OUT)//1024} KB)")


if __name__ == "__main__":
    build()
