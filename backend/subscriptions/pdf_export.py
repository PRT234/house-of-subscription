from io import BytesIO
from decimal import Decimal
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_subscriptions_pdf(user, subscriptions, summary_data) -> BytesIO:
    """
    Generates a professional financial PDF statement of the user's subscriptions.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    elements = []
    styles = getSampleStyleSheet()

    # Document Header Title
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#1E1B4B'),
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=14
    )

    elements.append(Paragraph("House of Subscriptions — Financial Statement", title_style))
    user_name = getattr(user, 'display_name', '') or 'User'
    elements.append(Paragraph(
        f"Account: <b>{user_name}</b> ({user.email}) &nbsp;|&nbsp; Date: <b>{summary_data.get('date', '')}</b> &nbsp;|&nbsp; Currency: <b>{summary_data.get('currency', 'INR')}</b>",
        subtitle_style
    ))
    elements.append(Spacer(1, 10))

    # Summary Strip Box
    curr = summary_data.get('currency', 'INR')
    m_tot = summary_data.get('monthly_total', 0.0)
    y_proj = summary_data.get('yearly_projected', 0.0)
    act_cnt = summary_data.get('active_count', 0)
    cat_cnt = summary_data.get('categories_count', 0)

    summary_table_data = [
        ["Monthly Run-Rate", "Annual Projected", "Active Subscriptions", "Categories Count"],
        [
            f"{curr} {m_tot:,.2f}",
            f"{curr} {y_proj:,.2f}",
            str(act_cnt),
            str(cat_cnt)
        ]
    ]
    t_summary = Table(summary_table_data, colWidths=[135, 135, 135, 135])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EEF2FF')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#4338CA')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, 1), 12),
        ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor('#1E1B4B')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#C7D2FE')),
    ]))
    elements.append(t_summary)
    elements.append(Spacer(1, 18))

    # Section Heading
    sec_heading = ParagraphStyle(
        'SecHeading',
        parent=styles['Heading2'],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=8
    )
    elements.append(Paragraph("Subscriptions Breakdown", sec_heading))

    # Detailed Subscriptions Table
    headers = ["Service Name", "Category", "Billing", "Next Renewal", "Your Share", "Status"]
    table_rows = [headers]

    for s in subscriptions:
        sub_name = s.name
        cat = (s.category or 'other').title()
        freq = (s.billing_frequency or 'monthly').capitalize()
        renewal = str(s.next_renewal_date)
        share_val = getattr(s, 'your_share', None)
        if share_val is None:
            share_val = s.amount
        share_str = f"{s.currency} {Decimal(str(share_val)):,.2f}"
        status_str = (s.status or 'active').capitalize()

        table_rows.append([sub_name, cat, freq, renewal, share_str, status_str])

    if len(table_rows) == 1:
        table_rows.append(["No subscriptions found.", "-", "-", "-", "-", "-"])

    t_details = Table(table_rows, colWidths=[150, 80, 75, 85, 80, 70])
    t_details.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1B4B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, 0), 'LEFT'),
        ('ALIGN', (4, 1), (4, -1), 'RIGHT'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('FONTSIZE', (0, 1), (-1, -1), 8.5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(t_details)
    elements.append(Spacer(1, 20))

    # Footer note
    footer_style = ParagraphStyle(
        'FooterStyle',
        parent=styles['Normal'],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#94A3B8')
    )
    elements.append(Paragraph(
        "Generated securely by House of Subscriptions. For questions or discrepancies, review your connected services at houseofsubscriptions.com.",
        footer_style
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer
