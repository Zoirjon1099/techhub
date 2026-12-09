from django.contrib import admin
from django.utils.html import format_html

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    """Buyurtma sahifasi ichida uning tarkibidagi tovar/xizmatlarni jadval sifatida ko'rsatadi."""

    model = OrderItem
    extra = 1
    autocomplete_fields = ('item',)
    readonly_fields = ('line_subtotal',)
    fields = ('item', 'quantity', 'unit_price', 'line_subtotal')

    @admin.display(description='Qator summasi')
    def line_subtotal(self, obj):
        if obj.pk:
            return f"{obj.subtotal:,.0f} so'm"
        return '—'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'client',
        'specialist',
        'colored_status',
        'formatted_total',
        'scheduled_at',
        'created_at',
    )
    list_display_links = ('id', 'client')
    list_filter = ('status', 'specialist', 'created_at')
    search_fields = (
        'id',
        'client__phone_number',
        'client__full_name',
        'specialist__phone_number',
        'address',
    )
    autocomplete_fields = ('client', 'specialist')
    readonly_fields = ('total_price', 'attachment_preview', 'created_at', 'updated_at')
    inlines = [OrderItemInline]

    fieldsets = (
        ("Asosiy ma'lumotlar", {'fields': ('client', 'specialist', 'status', 'scheduled_at')}),
        ('Manzil va izoh', {'fields': ('address', 'comment', 'attachment', 'attachment_preview')}),
        ("Moliyaviy va vaqt ma'lumotlari", {'fields': ('total_price', 'created_at', 'updated_at')}),
    )

    @admin.display(description='Holati')
    def colored_status(self, obj):
        colors = {
            Order.Status.NEW: '#2563eb',
            Order.Status.CONFIRMED: '#7c3aed',
            Order.Status.IN_PROGRESS: '#d97706',
            Order.Status.COMPLETED: '#059669',
            Order.Status.CANCELLED: '#dc2626',
        }
        color = colors.get(obj.status, '#4b5563')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 10px;border-radius:12px;font-size:12px;font-weight:600;">{}</span>',
            color,
            obj.get_status_display(),
        )

    @admin.display(description='Umumiy summa')
    def formatted_total(self, obj):
        return f"{obj.total_price:,.0f} so'm"

    @admin.display(description="Ilova rasm ko'rinishi")
    def attachment_preview(self, obj):
        if obj.attachment:
            return format_html(
                '<a href="{0}" target="_blank"><img src="{0}" style="max-height:180px;border-radius:8px;" /></a>',
                obj.attachment.url,
            )
        return 'Rasm biriktirilmagan'

    def save_related(self, request, form, formsets, change):
        """Admin panelda OrderItem lar saqlangach, Order.total_price ni avtomatik yangilaydi."""
        super().save_related(request, form, formsets, change)
        form.instance.recalculate_total(save=True)
