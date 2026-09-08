"""
Situation report (SITREP) as a PDF.

Officials work in documents. This turns a forecast into a one-page situation
report they can file, print, or forward: the scenario, a valley-wide status
table, the settlements at risk with their lead times, and the recommended
action. Generated server-side with reportlab, returned as application/pdf.
"""
import io
from datetime import datetime, timezone

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle)

BAND = {"RED": colors.HexColor("#c0392b"), "ORANGE": colors.HexColor("#d98324"),
        "YELLOW": colors.HexColor("#b8a72b"), "GREEN": colors.HexColor("#2e8b57")}
INK = colors.HexColor("#1c2430")
DIM = colors.HexColor("#55606f")
LINE = colors.HexColor("#d6dbe2")


def _st(name, **kw):
    return ParagraphStyle(name, parent=getSampleStyleSheet()["Normal"], **kw)


def build_sitrep(res, issued_by="District Disaster Management Officer",
                 district="Rudraprayag"):
    """Build a SITREP PDF (bytes) from an engine run result."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=16 * mm, bottomMargin=14 * mm,
                            title="Tarang Situation Report")
    body = _st("b", fontSize=10, leading=14, textColor=INK, spaceAfter=6)
    dim = _st("d", fontSize=9.5, leading=13, textColor=DIM)
    h = _st("h", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=INK,
            spaceBefore=12, spaceAfter=5)
    title = _st("t", fontName="Helvetica-Bold", fontSize=20, leading=23, textColor=INK)
    cell = _st("c", fontSize=9, leading=12, textColor=INK)
    cellw = _st("cw", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.white)

    E = []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    worst = res.get("worst", "GREEN")
    settlements = res.get("settlements", [])
    at_risk = [s for s in settlements if s["alert"] in ("RED", "ORANGE")]
    sc = res.get("scenario", {})

    E.append(Paragraph("TARANG — Flash-Flood Situation Report", title))
    E.append(Paragraph("Mandakini valley &nbsp;·&nbsp; SIH26192 &nbsp;·&nbsp; "
                       "Team Prahari (prototype)", dim))
    E.append(Spacer(1, 6))
    E.append(Table([[
        Paragraph(f"<b>Issued</b><br/>{now}", cell),
        Paragraph(f"<b>By</b><br/>{issued_by}, {district}", cell),
        Paragraph(f"<b>Overall status</b><br/>{worst}", cell),
        Paragraph(f"<b>Scenario</b><br/>{sc.get('label', '-')}", cell),
    ]], colWidths=[38 * mm, 55 * mm, 30 * mm, 47 * mm], style=TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ])))

    E.append(Paragraph("Summary", h))
    if at_risk:
        pop = sum(s.get("population", 0) for s in at_risk)
        lead = min((s["lead_time_min"] for s in at_risk if s["lead_time_min"] > 0),
                   default=0)
        E.append(Paragraph(
            f"<b>{len(at_risk)}</b> settlement(s) at risk, approximately "
            f"<b>{pop:,}</b> people. Shortest lead time <b>{round(lead)} minutes</b>. "
            f"Immediate action advised for RED settlements.", body))
    else:
        E.append(Paragraph("No settlement is above the alert threshold for this "
                           "scenario.", body))

    E.append(Paragraph("Valley status", h))
    head = ["Settlement", "Alert", "Peak m³/s", "Lead (min)", "Catchment km²", "Unstable slope"]
    rows = [[Paragraph(x, _st("hh", fontName="Helvetica-Bold", fontSize=9,
                              textColor=DIM)) for x in head]]
    data_styles = [
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]
    for i, s in enumerate(settlements, start=1):
        band = s["alert"]
        pill = Table([[Paragraph(band, cellw)]], colWidths=[18 * mm],
                     style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), BAND[band]),
                                       ("TOPPADDING", (0, 0), (-1, -1), 2),
                                       ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                       ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        rows.append([
            Paragraph(s["settlement"], cell), pill,
            Paragraph(f"{s['peak_discharge_m3s']:,.0f}", cell),
            Paragraph(f"{s['lead_time_min']:.0f}", cell),
            Paragraph(f"{s['catchment_km2']:.1f}", cell),
            Paragraph(f"{s['landslide_unstable_slope_pct']:.0f}%", cell),
        ])
    E.append(Table(rows, colWidths=[34 * mm, 22 * mm, 24 * mm, 24 * mm, 28 * mm, 28 * mm],
                   style=TableStyle(data_styles)))

    E.append(Paragraph("Recommended action", h))
    if any(s["alert"] == "RED" for s in settlements):
        reds = ", ".join(s["settlement"] for s in settlements if s["alert"] == "RED")
        E.append(Paragraph(
            f"Issue immediate evacuation advisory for: <b>{reds}</b>. Move residents "
            f"to high ground away from the river. Alert downstream settlements. "
            f"CAP messages dispatched via NDMA SACHET.", body))
    elif at_risk:
        E.append(Paragraph("Place at-risk settlements on standby; pre-position "
                           "response teams; monitor the live feed.", body))
    else:
        E.append(Paragraph("Continue routine monitoring.", body))

    E.append(Spacer(1, 10))
    E.append(Paragraph("Generated by Tarang. Prototype for SIH 2026 — not an "
                       "official government document. Model: SCS-CN, Kirpich, unit "
                       "hydrograph, valley routing; rainfall from GPM IMERG / gauge.", dim))

    doc.build(E)
    return buf.getvalue()
