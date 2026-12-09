from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """Gadjetlar va ta'mirlash xizmatlari kategoriyalari."""

    name = models.CharField(
        max_length=120,
        unique=True,
        verbose_name='Kategoriya nomi',
    )
    slug = models.SlugField(
        max_length=140,
        unique=True,
        blank=True,
        verbose_name='Slug (URL manzil)',
        help_text="Bo'sh qoldirilsa, nomidan avtomatik yaratiladi.",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Faol',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan sana')

    class Meta:
        verbose_name = 'Kategoriya'
        verbose_name_plural = 'Kategoriyalar'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or 'kategoriya'
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Item(models.Model):
    """Sotiladigan gadjet (product) yoki ta'mirlash xizmati (service)."""

    class ItemType(models.TextChoices):
        PRODUCT = 'product', 'Mahsulot (Gadjet)'
        SERVICE = 'service', "Xizmat (Ta'mirlash)"

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='items',
        verbose_name='Kategoriya',
    )
    item_type = models.CharField(
        max_length=20,
        choices=ItemType.choices,
        default=ItemType.PRODUCT,
        verbose_name='Turi',
        db_index=True,
    )
    name = models.CharField(
        max_length=200,
        verbose_name='Nomi',
        db_index=True,
    )
    description = models.TextField(
        blank=True,
        verbose_name='Batafsil tavsif',
    )
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Narxi (so'm)",
    )
    stock_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Ombor qoldig'i",
        help_text="Faqat 'Mahsulot' turi uchun hisobga olinadi. Xizmatlar uchun 0 qoldirish mumkin.",
    )
    image = models.ImageField(
        upload_to='items/',
        blank=True,
        null=True,
        verbose_name='Rasmi',
    )
    is_available = models.BooleanField(
        default=True,
        verbose_name='Sotuvda mavjud',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan sana')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Yangilangan sana')

    class Meta:
        verbose_name = 'Mahsulot / Xizmat'
        verbose_name_plural = 'Mahsulotlar va Xizmatlar'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_item_type_display()}] {self.name} — {self.price:,.0f} so'm"
