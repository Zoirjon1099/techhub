"""Ombor qoldig'ini buyurtma bilan bir xil ushlab turish.

Qoida: bekor qilinmagan buyurtma o'zidagi mahsulotlarni ombordan olib turadi, bekor qilingani esa
hech narsa olmaydi. Shuning uchun buyurtma saqlangandan keyin faqat oldingi va yangi holat farqi
omborga yoziladi: qayta-qayta saqlash qoldiqni o'zgartirmaydi.
"""

from collections import Counter

from django.db.models import Sum

from apps.menu.models import Item

from .models import Order, OrderItem


class NotEnoughStock(Exception):
    """Buyurtmaga kerakli mahsulot omborda yetarli emas."""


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
    """Farqni omborga yozadi. [(mahsulot nomi, farq)] qaytaradi: musbat - qaytdi, manfiy - olindi.

    Biror mahsulot yetmasa NotEnoughStock beradi va hech narsani o'zgartirmaydi.
    """
    changes = {
        item_id: before[item_id] - after[item_id]
        for item_id in before.keys() | after.keys()
        if before[item_id] != after[item_id]
    }
    items = list(Item.objects.select_for_update().filter(pk__in=changes).order_by('pk'))
    missing = [
        f"'{item.name}' uchun omborda yetarli qoldiq yo'q. "
        f'Mavjud: {item.stock_quantity} dona, kerak: {-changes[item.pk]} dona.'
        for item in items
        if item.stock_quantity + changes[item.pk] < 0
    ]
    if missing:
        raise NotEnoughStock(' '.join(missing))
    for item in items:
        item.stock_quantity += changes[item.pk]
        item.save(update_fields=['stock_quantity', 'updated_at'])
    return [(item.name, changes[item.pk]) for item in items]
