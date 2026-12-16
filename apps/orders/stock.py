"""Ombor qoidasi: mahsulot faqat to'lovi qabul qilingan buyurtma uchun ombordan ayriladi.

- to'langan buyurtma mahsulotni ombordan olib turadi (Item.stock_quantity kamaygan bo'ladi);
- tasdiqlangan, lekin hali to'lanmagani band qiladi: stock_quantity o'zgarmaydi, boshqalar ololmaydi;
- yangi va bekor qilingan buyurtma omborga ta'sir qilmaydi.

Buyurtma saqlangandan keyin faqat oldingi va yangi holat farqi yoziladi: qayta-qayta saqlash
qoldiqni o'zgartirmaydi.
"""

from collections import Counter
from typing import NamedTuple

from django.db.models import OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce

from apps.menu.models import Item

from .models import Order, OrderItem

HELD = Q(order__paid_at__isnull=True, order__status__in=Order.HOLDING_STATUSES)


class NotEnoughStock(Exception):
    """Buyurtmaga kerakli mahsulot omborda yetarli emas."""


class Claim(NamedTuple):
    """Bitta buyurtmaning ombordagi ulushi: {item_id: soni}."""

    sold: Counter
    held: Counter

    def total(self, item_id):
        return self.sold[item_id] + self.held[item_id]


class Move(NamedTuple):
    name: str
    sold: int
    held: int


def share(order, products):
    """Shu holatdagi buyurtma `products` ni qanday olib turishi."""
    return Claim(
        products if order.takes_stock else Counter(),
        products if order.holds_stock else Counter(),
    )


def claim(order_id):
    """Bazadagi buyurtmaning ulushi.

    Buyurtma qatorini tranzaksiya oxirigacha qulflaydi: "Saqlash" ikki marta bosilsa ham
    qoldiq bir marta o'zgaradi.
    """
    if order_id is None:
        return Claim(Counter(), Counter())
    order = Order.objects.select_for_update().only('status', 'paid_at').get(pk=order_id)
    rows = OrderItem.objects.filter(order_id=order_id, item__item_type=Item.ItemType.PRODUCT)
    return share(order, _count(rows))


def _count(rows):
    return Counter(dict(rows.order_by().values_list('item_id').annotate(total=Sum('quantity'))))


def lock(item_ids):
    return list(
        Item.objects.select_for_update()
        .filter(pk__in=item_ids, item_type=Item.ItemType.PRODUCT)
        .order_by('pk')
    )


def lacking(items, order_id, before, after):
    """Yetmaydigan mahsulotlar: {item_id: shu buyurtma olishi mumkin bo'lgan soni}.

    `items` avval lock() bilan qulflangan bo'lishi shart. Band sonlari qulfdan keyin alohida
    so'rovda o'qiladi: bitta so'rovda o'qilsa, hozirgina tugagan boshqa tranzaksiya ko'rinmaydi.
    """
    others = _count(
        OrderItem.objects.filter(HELD, item__in=[item.pk for item in items]).exclude(
            order_id=order_id
        )
    )
    short = {}
    for item in items:
        in_store = item.stock_quantity + before.sold[item.pk]
        free = in_store - others[item.pk]
        need = after.total(item.pk)
        # Ulushi oshmagan buyurtmaga eski bandi yetarli, lekin yo'q narsani sotib bo'lmaydi
        if after.sold[item.pk] > in_store or (need > before.total(item.pk) and need > free):
            short[item.pk] = max(free, 0)
    return short


def settle(before, order_id):
    """Saqlangan buyurtmaning farqini omborga yozadi va o'zgarishlarni ([Move]) qaytaradi.

    Biror mahsulot yetmasa NotEnoughStock beradi va hech narsani o'zgartirmaydi.
    """
    after = claim(order_id)
    items = lock({key for part in (*before, *after) for key in part})
    short = lacking(items, order_id, before, after)
    if short:
        raise NotEnoughStock(
            ' '.join(
                f"'{item.name}' uchun omborda yetarli qoldiq yo'q. "
                f'Mavjud: {short[item.pk]} dona, kerak: {after.total(item.pk)} dona.'
                for item in items
                if item.pk in short
            )
        )
    moves = []
    for item in items:
        sold = after.sold[item.pk] - before.sold[item.pk]
        held = after.held[item.pk] - before.held[item.pk]
        if sold:
            item.stock_quantity -= sold
            item.save(update_fields=['stock_quantity', 'updated_at'])
        if sold or held:
            moves.append(Move(item.name, sold, held))
    return moves


def with_held(items):
    """Har bir mahsulotga `held` (to'lovi kutilayotgan buyurtmalardagi soni) ni qo'shadi."""
    rows = (
        OrderItem.objects.filter(HELD, item=OuterRef('pk'))
        .order_by()
        .values('item')
        .annotate(total=Sum('quantity'))
        .values('total')
    )
    return items.annotate(held=Coalesce(Subquery(rows), 0))


def free(item):
    """Yangi mijoz olishi mumkin bo'lgan soni. `item` with_held() dan o'tgan yoki yangi bo'ladi."""
    return max(item.stock_quantity - getattr(item, 'held', 0), 0)
