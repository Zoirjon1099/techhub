"""Panelda bir xil ko'rinadigan summa, sana va holat belgilari."""

from decimal import Decimal

from django.utils import timezone
from django.utils.html import format_html

NBSP = ' '
MONTHS = (
    'yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun',
    'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr',
)
WEEKDAYS = ('dushanba', 'seshanba', 'chorshanba', 'payshanba', 'juma', 'shanba', 'yakshanba')
WEEKDAYS_SHORT = ('Du', 'Se', 'Cho', 'Pa', 'Ju', 'Sha', 'Yak')


def group_digits(value):
    """5739000 -> '5 739 000'. Tiyin bo'lsa, vergul bilan qo'shiladi."""
    number = Decimal(value)
    if number == number.to_integral_value():
        return f'{int(number):,}'.replace(',', NBSP)
    return f'{number:,.2f}'.replace(',', NBSP).replace('.', ',')


def som(value):
    return f"{group_digits(value or 0)}{NBSP}so'm"


def day_label(day):
    return f'{day.day}-{MONTHS[day.month - 1]}'


def when(moment):
    """Yaqin vaqtni odam tilida yozadi: 'bugun 18:40', 'kecha 09:15', '9-dekabr'."""
    local = timezone.localtime(moment)
    days = (timezone.localdate() - local.date()).days
    if days == 0:
        return f'bugun {local:%H:%M}'
    if days == 1:
        return f'kecha {local:%H:%M}'
    if days == -1:
        return f'ertaga {local:%H:%M}'
    if days < 0:
        return f'{day_label(local.date())} {local:%H:%M}'
    return day_label(local.date())


def status_badge(order):
    return format_html(
        '<span class="st st--{}">{}</span>',
        order.status,
        order.get_status_display(),
    )


def payment_badge(order):
    if order.is_paid:
        return format_html('<span class="st st--paid">{}</span>', "To'langan")
    if order.status == order.Status.CANCELLED:
        return ''
    return format_html('<span class="st st--unpaid">{}</span>', "To'lanmagan")


def payment_note(order):
    """'bugun 14:20, naqd'. Eski buyurtmalarda to'lov usuli yozilmagan."""
    parts = [when(order.paid_at)]
    if order.payment_method:
        parts.append(order.get_payment_method_display().lower())
    return ', '.join(parts)


def phone_link(phone):
    digits = phone.removeprefix('+998')
    text = phone
    if phone.startswith('+998') and len(digits) == 9:
        text = NBSP.join(('+998', digits[:2], digits[2:5], digits[5:7], digits[7:]))
    return format_html('<a class="tel" href="tel:{}">{}</a>', phone, text)


def order_summary(order, limit=2):
    """'AirPods Pro 2 × 1, Ekran almashtirish × 1 va yana 3 ta'."""
    rows = list(order.items.all())
    parts = [f'{row.item.name}{NBSP}×{NBSP}{row.quantity}' for row in rows[:limit]]
    if len(rows) > limit:
        parts.append(f'yana {len(rows) - limit} ta')
    return ', '.join(parts)
