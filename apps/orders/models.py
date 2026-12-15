from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.menu.models import Item


class Order(models.Model):
    """Mijozning mahsulot buyurtmasi yoki ta'mirlash servisiga arizasi."""

    class Status(models.TextChoices):
        NEW = 'new', 'Yangi'
        CONFIRMED = 'confirmed', 'Tasdiqlangan'
        IN_PROGRESS = 'in_progress', 'Jarayonda (Ustada)'
        COMPLETED = 'completed', 'Yakunlangan'
        CANCELLED = 'cancelled', 'Bekor qilingan'

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='client_orders',
        verbose_name='Mijoz',
    )
    specialist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_orders',
        limit_choices_to={'role': 'specialist'},
        verbose_name='Biriktirilgan usta',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name='Holati',
        db_index=True,
    )
    scheduled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Belgilangan vaqt (ta'mirlash / yetkazish)",
    )
    total_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0)],
        verbose_name="Umumiy summa (so'm)",
    )
    address = models.CharField(
        max_length=255,
        verbose_name='Manzil',
    )
    comment = models.TextField(
        blank=True,
        verbose_name='Mijoz izohi / Nosozlik tavsifi',
    )
    attachment = models.ImageField(
        upload_to='orders/attachments/',
        null=True,
        blank=True,
        verbose_name='Ilova rasm (masalan, singan ekran rasmi)',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan vaqt')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Yangilangan vaqt')

    class Meta:
        verbose_name = 'Buyurtma'
        verbose_name_plural = 'Buyurtmalar'
        ordering = ['-created_at']

    def __str__(self):
        return f'Buyurtma #{self.pk} — {self.client.phone_number} ({self.get_status_display()})'

    def recalculate_total(self, save=True):
        """Buyurtma umumiy summasini uning barcha OrderItem lari asosida qayta hisoblaydi."""
        # order_by() bazadan qayta o'qitadi: prefetch qilingan ro'yxat eskirgan bo'lishi mumkin
        total = sum(
            (item.unit_price * item.quantity for item in self.items.order_by('pk')),
            Decimal('0.00'),
        )
        self.total_price = total
        if save:
            self.save(update_fields=['total_price', 'updated_at'])
        return total


class OrderItem(models.Model):
    """Buyurtma ichidagi har bir aniq mahsulot yoki xizmat qatori."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Buyurtma',
    )
    item = models.ForeignKey(
        Item,
        on_delete=models.PROTECT,
        related_name='order_items',
        verbose_name='Mahsulot / Xizmat',
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='Soni',
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Birlik narxi (buyurtma paytidagi)',
        help_text="Kelajakda tovar narxi o'zgarsa ham eski buyurtma narxi o'zgarmasligi uchun saqlanadi.",
    )

    class Meta:
        verbose_name = 'Buyurtma elementi'
        verbose_name_plural = 'Buyurtma elementlari'
        unique_together = ('order', 'item')

    def __str__(self):
        return f'{self.item.name} x {self.quantity} (Buyurtma #{self.order_id})'

    @property
    def subtotal(self):
        """Ushbu qatorning umumiy narxi (unit_price * quantity)."""
        return self.unit_price * self.quantity
