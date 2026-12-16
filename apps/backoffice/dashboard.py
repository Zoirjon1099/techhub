"""Bosh sahifa ma'lumotlari. Har bir bo'lim faqat ko'rish huquqi bor xodimga chiqadi."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.menu.models import Item
from apps.orders import stock
from apps.orders.models import Order

from .formats import WEEKDAYS_SHORT, day_label, order_summary, som, when

LOW_STOCK = 3  # saytdagi "3 dona qoldi" belgisi bilan bir xil chegara
QUEUE_SIZE = 6
WEEK = 7


def lost_images(names):
    """Bazada yozuvi bor, lekin fayli yo'qolgan rasmlar."""
    names = set(names)
    storage = Item._meta.get_field('image').storage
    if hasattr(storage, 'missing'):
        return storage.missing(names)
    return {name for name in names if not storage.exists(name)}


def sales_by_day(today):
    """Oxirgi 7 kunda puli qabul qilingan buyurtmalar, bekor qilinganlarisiz."""
    start = today - timedelta(days=WEEK - 1)
    rows = (
        Order.objects.exclude(status=Order.Status.CANCELLED)
        .filter(paid_at__date__gte=start)
        .annotate(day=TruncDate('paid_at'))
        .values('day')
        .annotate(total=Sum('total_price'), orders=Count('id'))
        .order_by('day')
    )
    found = {row['day']: row for row in rows}
    top = max((row['total'] for row in found.values()), default=Decimal(0))
    days = []
    for shift in range(WEEK):
        day = start + timedelta(days=shift)
        row = found.get(day, {'total': Decimal(0), 'orders': 0})
        days.append(
            {
                'short': 'Bugun' if day == today else WEEKDAYS_SHORT[day.weekday()],
                'label': day_label(day),
                'total': row['total'],
                'money': som(row['total']),
                'orders': row['orders'],
                'height': round(float(row['total'] / top) * 100, 1) if top else 0,
                'is_today': day == today,
            }
        )
    return days


def order_rows(queryset):
    queryset = queryset.select_related('client', 'specialist').prefetch_related('items__item')
    return [
        {
            'id': order.pk,
            'order': order,
            'client': order.client.full_name or order.client.phone_number,
            'phone': order.client.phone_number,
            'summary': order_summary(order) or 'Tarkibi kiritilmagan',
            'money': som(order.total_price),
            'when': when(order.created_at),
            'scheduled': when(order.scheduled_at) if order.scheduled_at else '',
            'specialist': (order.specialist.full_name or order.specialist.phone_number)
            if order.specialist
            else '',
        }
        for order in queryset
    ]


def build_dashboard(user):
    today = timezone.localdate()
    data = {}

    if user.has_perm('orders.view_order'):
        counts = dict(
            Order.objects.order_by().values_list('status').annotate(total=Count('id'))
        )
        in_work = (Order.Status.CONFIRMED, Order.Status.IN_PROGRESS)
        week = sales_by_day(today)
        data['sales'] = {
            'today': week[-1],
            'week': week,
            'week_money': som(sum((day['total'] for day in week), Decimal(0))),
            'empty': not any(day['orders'] for day in week),
        }
        # Eng uzoq kutayotgani birinchi turadi
        data['new'] = {
            'count': counts.get(Order.Status.NEW, 0),
            'rows': order_rows(
                Order.objects.filter(status=Order.Status.NEW).order_by('created_at')[:QUEUE_SIZE]
            ),
        }
        data['work'] = {
            'count': sum(counts.get(status, 0) for status in in_work),
            'rows': order_rows(
                Order.objects.filter(status__in=in_work).order_by(
                    F('scheduled_at').asc(nulls_last=True), 'created_at'
                )[:QUEUE_SIZE]
            ),
        }

    if user.has_perm('menu.view_item'):
        products = Item.objects.filter(item_type=Item.ItemType.PRODUCT, is_available=True)
        low = (
            stock.with_held(products)
            .filter(stock_quantity__lte=F('held') + LOW_STOCK)
            .order_by(F('stock_quantity') - F('held'), 'name')
        )
        data['low'] = {
            'count': low.count(),
            'rows': [
                {'pk': item.pk, 'name': item.name, 'free': stock.free(item)}
                for item in low[:QUEUE_SIZE]
            ],
        }

        images = dict(
            Item.objects.filter(is_available=True).order_by().values_list('pk', 'image')
        )
        lost = lost_images(name for name in images.values() if name)
        without = [pk for pk, name in images.items() if not name or name in lost]
        data['no_image'] = {
            'count': len(without),
            'rows': Item.objects.filter(pk__in=without).order_by('name')[:QUEUE_SIZE],
        }

    return data
