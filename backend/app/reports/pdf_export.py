import io
from typing import List, Dict, Any
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from backend.app.models.models import Scan, Finding


def generate_pdf_report(scan: Scan, findings: List[Finding]) -> bytes:
    """
    Generate professional executive PDF report using ReportLab (FR-6.4).
    Color coded according to SRS 4.1 (Red=Critical, Orange=High, Yellow=Medium, Grey=Low).
    Includes legal warning regarding sensitive information (SRS 7.1).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b'),
        spaceAfter=15
    )
    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=12,
        spaceAfter=8
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#334155')
    )
    warning_style = ParagraphStyle(
        'Warning',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor('#dc2626')
    )

    elements = []

    # Title & Subtitle
    elements.append(Paragraph("Personal Data Exposure Scanner (PDES)", title_style))
    scan_date = scan.created_at.strftime("%Y-%m-%d %H:%M:%S UTC") if scan.created_at else datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    elements.append(Paragraph(f"Security Scan Report &bull; Target: {scan.target_reference} &bull; Generated: {scan_date}", subtitle_style))
    elements.append(Spacer(1, 10))

    # Summary Statistics
    summary = scan.summary or {}
    total_findings = summary.get("total_findings", len(findings))
    critical_cnt = summary.get("critical", sum(1 for f in findings if f.risk_level == "Critical"))
    high_cnt = summary.get("high", sum(1 for f in findings if f.risk_level == "High"))
    medium_cnt = summary.get("medium", sum(1 for f in findings if f.risk_level == "Medium"))
    low_cnt = summary.get("low", sum(1 for f in findings if f.risk_level == "Low"))

    summary_data = [
        ["Total Files Scanned", "Total Findings", "Critical", "High", "Medium", "Low"],
        [
            str(scan.scanned_files),
            str(total_findings),
            str(critical_cnt),
            str(high_cnt),
            str(medium_cnt),
            str(low_cnt)
        ]
    ]

    summary_table = Table(summary_data, colWidths=[90, 85, 85, 85, 85, 85])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        # Highlight risk counts
        ('TEXTCOLOR', (2, 1), (2, 1), colors.HexColor('#dc2626')), # Critical red
        ('TEXTCOLOR', (3, 1), (3, 1), colors.HexColor('#ea580c')), # High orange
        ('TEXTCOLOR', (4, 1), (4, 1), colors.HexColor('#ca8a04')), # Medium yellow
        ('TEXTCOLOR', (5, 1), (5, 1), colors.HexColor('#64748b')), # Low grey
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold')
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 15))

    # Findings Section
    elements.append(Paragraph(f"Detailed Exposure Findings ({len(findings)} Records)", h2_style))

    # Table columns: Risk, Entity, File:Line, Masked Value, Justification
    table_header = ["Risk Level", "Entity Type", "Location", "Masked Value", "Risk Justification"]
    table_rows = [table_header]

    for f in findings[:150]:  # Cap at 150 findings for crisp PDF rendering
        loc = f"Line {f.line_number}"
        if f.file:
            path_short = f.file.file_path.split("/")[-1] if "/" in f.file.file_path else f.file.file_path.split("\\")[-1]
            loc = f"{path_short}:{f.line_number}"

        table_rows.append([
            f.risk_level,
            f.entity_type.replace('_', ' ').title(),
            loc,
            f.masked_value,
            Paragraph(f.justification, body_style)
        ])

    findings_table = Table(table_rows, colWidths=[65, 80, 95, 110, 190])
    
    t_styles = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTSIZE', (0, 1), (-1, -1), 8)
    ]

    # Color code risk levels per row
    for row_idx, f in enumerate(findings[:150], start=1):
        if f.risk_level == "Critical":
            t_styles.append(('TEXTCOLOR', (0, row_idx), (0, row_idx), colors.HexColor('#dc2626')))
        elif f.risk_level == "High":
            t_styles.append(('TEXTCOLOR', (0, row_idx), (0, row_idx), colors.HexColor('#ea580c')))
        elif f.risk_level == "Medium":
            t_styles.append(('TEXTCOLOR', (0, row_idx), (0, row_idx), colors.HexColor('#ca8a04')))
        else:
            t_styles.append(('TEXTCOLOR', (0, row_idx), (0, row_idx), colors.HexColor('#64748b')))
        t_styles.append(('FONTNAME', (0, row_idx), (0, row_idx), 'Helvetica-Bold'))

    findings_table.setStyle(TableStyle(t_styles))
    elements.append(findings_table)
    elements.append(Spacer(1, 20))

    # Legal Disclaimer
    legal_text = (
        "CONFIDENTIALITY NOTICE & LEGAL DISCLAIMER: Scan results and exported reports contain "
        "sensitive data identifiers and should be handled with extreme care. PDES is a detection aid and "
        "does not guarantee complete identification of all sensitive data or absolute absence of risk."
    )
    elements.append(Paragraph(legal_text, warning_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
