from io import BytesIO

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape


def _format_uzs(amount):
    """Raqamni '15 400 000 so'm' ko'rinishida chiroyli formatlaydi."""
    return f"{amount:,.0f}".replace(',', ' ') + " so'm"


def _e(value):
    """Foydalanuvchi matnini ReportLab Paragraph (XML) uchun xavfsiz qiladi."""
    return escape(str(value))


def generate_order_receipt_pdf(order):
    """Berilgan Order obyekti uchun xotirada (BytesIO) rasmiy PDF kvitansiya yaratadi."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"TechHub Kvitansiya #{order.id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TechHubTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        'TechHubSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#475569'),
        spaceAfter=14,
    )
    normal_style = ParagraphStyle(
        'TechHubNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
    )
    bold_style = ParagraphStyle(
        'TechHubBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
    )

    elements = []

    elements.append(Paragraph("TECHHUB — GADJETLAR DO'KONI VA TA'MIRLASH SERVISI", title_style))
    elements.append(
        Paragraph(
            f"Rasmiy elektron kvitansiya | Buyurtma raqami: #{order.id}",
            subtitle_style,
        )
    )

    created_local = timezone.localtime(order.created_at).strftime('%d.%m.%Y %H:%M')
    scheduled_str = (
        timezone.localtime(order.scheduled_at).strftime('%d.%m.%Y %H:%M')
        if order.scheduled_at
        else 'Belgilanmagan'
    )
    specialist_str = (
        f"{order.specialist.full_name or order.specialist.phone_number} ({order.specialist.phone_number})"
        if order.specialist
        else 'Hali biriktirilmagan'
    )

    payment_str = "To'lanmagan"
    if order.is_paid:
        payment_str = f"To'langan, {timezone.localtime(order.paid_at).strftime('%d.%m.%Y %H:%M')}"
        if order.payment_method:
            payment_str += f' ({order.get_payment_method_display().lower()})'

    meta_data = [
        [Paragraph("<b>Sana va vaqt:</b>", normal_style), Paragraph(created_local, normal_style)],
        [Paragraph("<b>Buyurtma holati:</b>", normal_style), Paragraph(_e(order.get_status_display()), bold_style)],
        [Paragraph("<b>To'lov:</b>", normal_style), Paragraph(_e(payment_str), bold_style)],
        [
            Paragraph("<b>Mijoz:</b>", normal_style),
            Paragraph(
                _e(f"{order.client.full_name or 'Kiritilmagan'} ({order.client.phone_number})"),
                normal_style,
            ),
        ],
        [Paragraph("<b>Biriktirilgan usta:</b>", normal_style), Paragraph(_e(specialist_str), normal_style)],
        [Paragraph("<b>Manzil:</b>", normal_style), Paragraph(_e(order.address or '-'), normal_style)],
        [Paragraph("<b>Belgilangan vaqt:</b>", normal_style), Paragraph(scheduled_str, normal_style)],
    ]

    if order.comment:
        meta_data.append(
            [Paragraph("<b>Izoh:</b>", normal_style), Paragraph(_e(order.comment), normal_style)]
        )

    meta_table = Table(meta_data, colWidths=[45 * mm, 129 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 14))

    items_data = [
        [
            Paragraph('<b>#</b>', bold_style),
            Paragraph('<b>Nomi</b>', bold_style),
            Paragraph('<b>Turi</b>', bold_style),
            Paragraph('<b>Soni</b>', bold_style),
            Paragraph('<b>Birlik narxi</b>', bold_style),
            Paragraph('<b>Jami</b>', bold_style),
        ]
    ]

    for idx, oi in enumerate(order.items.select_related('item').all(), start=1):
        type_label = 'Mahsulot' if oi.item.item_type == 'product' else 'Xizmat'
        items_data.append(
            [
                Paragraph(str(idx), normal_style),
                Paragraph(_e(oi.item.name), normal_style),
                Paragraph(type_label, normal_style),
                Paragraph(str(oi.quantity), normal_style),
                Paragraph(_format_uzs(oi.unit_price), normal_style),
                Paragraph(_format_uzs(oi.subtotal), bold_style),
            ]
        )

    items_data.append(
        [
            '',
            '',
            '',
            '',
            Paragraph('<b>UMUMIY SUMMA:</b>', bold_style),
            Paragraph(f"<b>{_format_uzs(order.total_price)}</b>", bold_style),
        ]
    )

    items_table = Table(
        items_data,
        colWidths=[10 * mm, 64 * mm, 22 * mm, 14 * mm, 32 * mm, 32 * mm],
    )
    items_table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dbeafe')),
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#eff6ff')),
                ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#94a3b8')),
                ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 7),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                ('ALIGN', (3, 0), (3, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 18))

    elements.append(
        Paragraph(
            "Xaridingiz va TechHub servisiga bildirgan ishonchingiz uchun rahmat! "
            "Ushbu hujjat elektron tizim orqali avtomatik shakllantirilgan.",
            subtitle_style,
        )
    )

    doc.build(elements)
    buffer.seek(0)
    return buffer
