"""Ombor qoldig'ini buyurtma bilan bir xil ushlab turish.

Qoida: bekor qilinmagan buyurtma o'zidagi mahsulotlarni ombordan olib turadi, bekor qilingani esa
hech narsa olmaydi. Shuning uchun buyurtma saqlangandan keyin faqat oldingi va yangi holat farqi
omborga yoziladi: qayta-qayta saqlash qoldiqni o'zgartirmaydi.
"""

from collections import Counter

from django.db.models import F, Sum
from django.utils import timezone

from apps.menu.models import Item

from .models import Order, OrderItem


def reserved(order_id):
    """Buyurtma hozir ombordan olib turgan mahsulotlar: {item_id: soni}.

    Buyurtma qatorini tranzaksiya oxirigacha qulflaydi: "Saqlash" ikki marta bosilsa ham
    qoldiq bir marta o'zgaradi.
    """
    if order_id is None:
        return Counter()
    order = Order.objects.select_for_update().only('status').get(pk=order_id)
    if order.status == Order.Status.CANCELLED:
        return Counter()
    rows = (
        OrderItem.objects.filter(order_id=order_id, item__item_type=Item.ItemType.PRODUCT)
        .values_list('item_id')
        .annotate(total=Sum('quantity'))
    )
    return Counter(dict(rows))


def settle(before, after):
    """Farqni omborga yozadi. [(mahsulot nomi, farq)] qaytaradi: musbat - qaytdi, manfiy - olindi."""
    moved = []
    for item_id in sorted(before.keys() | after.keys()):
        difference = before[item_id] - after[item_id]
        if difference:
            items = Item.objects.filter(pk=item_id)
            items.update(
                stock_quantity=F('stock_quantity') + difference, updated_at=timezone.now()
            )
            moved.append((items.get().name, difference))
    return moved
