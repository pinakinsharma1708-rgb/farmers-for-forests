"""
Task 4 - PDF Verification Report generation using ReportLab.
"""
import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)

from config import DOC_TYPE_LABELS

STATUS_COLORS = {
    "PASS": colors.HexColor("#d4edda"),
    "WARNING": colors.HexColor("#fff3cd"),
    "FAIL": colors.HexColor("#f8d7da"),
}
STATUS_TEXT_COLORS = {
    "PASS": colors.HexColor("#155724"),
    "WARNING": colors.HexColor("#856404"),
    "FAIL": colors.HexColor("#721c24"),
}

CHECK_LABELS = {
    "completeness": "Document Completeness",
    "name_consistency": "Name Consistency",
    "land_area_consistency": "Land Area Consistency",
    "clarity": "Document Clarity",
}


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", fontSize=18, leading=22, spaceAfter=4,
        textColor=colors.HexColor("#1b4332"), fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="ReportSubtitle", fontSize=11, leading=14,
        textColor=colors.HexColor("#555555"), spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeading", fontSize=13, leading=16, spaceBefore=14,
        spaceAfter=6, textColor=colors.HexColor("#1b4332"), fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="DetailText", fontSize=9.5, leading=13, textColor=colors.HexColor("#333333"),
    ))
    styles.add(ParagraphStyle(
        name="FooterText", fontSize=8, leading=10, textColor=colors.HexColor("#888888"),
        alignment=1,
    ))
    return styles


def _format_value(v):
    if v is None:
        return "-"
    if isinstance(v, list):
        return ", ".join(str(x) for x in v) if v else "-"
    if isinstance(v, bool):
        return "Yes" if v else "No"
    return str(v)


def _farmer_details_table(extracted_data: dict, styles):
    rows = [
        ["Farmer Name", _format_value(extracted_data.get("farmer_name"))],
        ["Village", _format_value(extracted_data.get("village"))],
        ["Taluka", _format_value(extracted_data.get("taluka"))],
        ["District", _format_value(extracted_data.get("district"))],
        ["Survey Number", _format_value(extracted_data.get("survey_number"))],
        ["PU-ID", _format_value(extracted_data.get("pu_id"))],
        ["Land Area (hectares)", _format_value(extracted_data.get("land_area_hectares"))],
    ]
    table = Table(rows, colWidths=[5 * cm, 10 * cm])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1b4332")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f8f4")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return table


def _summary_table(checks: dict, styles):
    header = ["Check", "Status", "Summary"]
    rows = [header]
    row_colors = []
    for key, label in CHECK_LABELS.items():
        check = checks.get(key, {})
        status = check.get("status", "WARNING")
        message = check.get("message", "")
        rows.append([label, status, Paragraph(message, styles["DetailText"])])
        row_colors.append(status)

    table = Table(rows, colWidths=[4.5 * cm, 2.5 * cm, 8 * cm], repeatRows=1)
    style_cmds = [
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b4332")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 1), (1, -1), "CENTER"),
        ("FONTNAME", (1, 1), (1, -1), "Helvetica-Bold"),
    ]
    for i, status in enumerate(row_colors, start=1):
        style_cmds.append(("BACKGROUND", (1, i), (1, i), STATUS_COLORS.get(status, colors.white)))
        style_cmds.append(("TEXTCOLOR", (1, i), (1, i), STATUS_TEXT_COLORS.get(status, colors.black)))

    table.setStyle(TableStyle(style_cmds))
    return table


def _check_detail_blocks(checks: dict, styles):
    blocks = []
    for key, label in CHECK_LABELS.items():
        check = checks.get(key, {})
        status = check.get("status", "WARNING")
        blocks.append(Paragraph(f"{label} — <b>{status}</b>", styles["SectionHeading"]))
        blocks.append(Paragraph(check.get("message", "No details available."), styles["DetailText"]))

        if key == "completeness":
            present = ", ".join(DOC_TYPE_LABELS.get(d, d) for d in check.get("present_docs", [])) or "None"
            missing = ", ".join(DOC_TYPE_LABELS.get(d, d) for d in check.get("missing_docs", [])) or "None"
            blocks.append(Paragraph(f"<b>Present documents:</b> {present}", styles["DetailText"]))
            blocks.append(Paragraph(f"<b>Missing documents:</b> {missing}", styles["DetailText"]))

        elif key == "name_consistency":
            names_found = check.get("names_found", {})
            for k, v in names_found.items():
                if v:
                    blocks.append(Paragraph(f"<b>{k.replace('_', ' ').title()}:</b> {v}", styles["DetailText"]))
            scores = check.get("match_scores", {})
            for k, v in scores.items():
                blocks.append(Paragraph(f"<b>{k.replace('_', ' ').title()} score:</b> {v}/100", styles["DetailText"]))

        elif key == "land_area_consistency":
            blocks.append(Paragraph(
                f"<b>Land Record area:</b> {_format_value(check.get('land_record_area'))} ha &nbsp;&nbsp; "
                f"<b>Agreement area:</b> {_format_value(check.get('agreement_area'))} ha",
                styles["DetailText"],
            ))

        elif key == "clarity":
            per_doc = check.get("per_document", {})
            for doc_type, info in per_doc.items():
                label_name = DOC_TYPE_LABELS.get(doc_type, doc_type)
                blocks.append(Paragraph(
                    f"<b>{label_name}:</b> score {info.get('score')}/100 — {info.get('status')}",
                    styles["DetailText"],
                ))

        blocks.append(Spacer(1, 8))
    return blocks


def generate_pdf_report(result: dict, output_path: str, session_id: str = None) -> str:
    """
    Builds a color-coded PASS/WARNING/FAIL PDF report from a verification
    result dict (the same shape returned by run_cross_verification / saved
    to result.json) and writes it to output_path. Returns output_path.

    NOTE on Devanagari text: ReportLab's built-in Helvetica/Times fonts do
    not include Devanagari glyphs, so Marathi names/villages will render as
    blank boxes in the PDF unless a Unicode font with Devanagari coverage
    (e.g. Noto Sans Devanagari) is registered. To enable correct rendering,
    download a .ttf such as NotoSansDevanagari-Regular.ttf, place it in this
    pipeline/ directory, and register it near the top of this function:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        pdfmetrics.registerFont(TTFont('NotoDevanagari', 'NotoSansDevanagari-Regular.ttf'))
    then set fontName='NotoDevanagari' on the relevant ParagraphStyle/TableStyle
    entries below. The JSON result and on-screen React dashboard already
    render Devanagari correctly since browsers handle Unicode natively.
    """
    styles = _styles()
    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
    )

    overall_status = result.get("overall_status", "WARNING")
    extracted_data = result.get("extracted_data", {})
    checks = result.get("checks", {})

    elements = []

    elements.append(Paragraph("Farmers For Forests — Carbon Credit Program", styles["ReportTitle"]))
    elements.append(Paragraph(
        f"Document Verification Report &nbsp;|&nbsp; Generated on "
        f"{datetime.datetime.now().strftime('%d %b %Y, %I:%M %p')}"
        + (f" &nbsp;|&nbsp; Session: {session_id}" if session_id else ""),
        styles["ReportSubtitle"],
    ))

    # Overall status banner
    banner = Table([[f"OVERALL STATUS: {overall_status}"]], colWidths=[15 * cm])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), STATUS_COLORS.get(overall_status, colors.white)),
        ("TEXTCOLOR", (0, 0), (-1, -1), STATUS_TEXT_COLORS.get(overall_status, colors.black)),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    elements.append(banner)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Farmer Details", styles["SectionHeading"]))
    elements.append(_farmer_details_table(extracted_data, styles))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Verification Summary", styles["SectionHeading"]))
    elements.append(_summary_table(checks, styles))
    elements.append(Spacer(1, 16))

    elements.append(PageBreak())
    elements.append(Paragraph("Detailed Check Results", styles["ReportTitle"]))
    elements.append(Spacer(1, 8))
    elements.extend(_check_detail_blocks(checks, styles))

    elements.append(Spacer(1, 20))
    elements.append(Paragraph("Generated by Document AI System — Farmers For Forests", styles["FooterText"]))

    doc.build(elements)
    return output_path
