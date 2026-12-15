from django.contrib import admin
from django.utils.html import format_html

from apps.backoffice.admin import TabsFilter, TechHubModelAdmin
from apps.backoffice.formats import order_summary, phone_link, som, status_badge, when
from apps.backoffice.widgets import MoneyInput

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    """Buyurtma sahifasi ichida uning tarkibidagi tovar/xizmatlarni jadval sifatida ko'rsatadi."""

    model = OrderItem
    verbose_name_plural = 'Buyurtma tarkibi'
    extra = 0
    autocomplete_fields = ('item',)
    readonly_fields = ('line_subtotal',)
    fields = ('item', 'quantity', 'unit_price', 'line_subtotal')

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'unit_price':
            kwargs['widget'] = MoneyInput
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @admin.display(description='Summasi')
    def line_subtotal(self, obj):
        return som(obj.subtotal) if obj.pk else ''


@admin.register(Order)
class OrderAdmin(TechHubModelAdmin):
    list_display = ('number', 'client_info', 'contents', 'state', 'total')
    list_display_links = ('number',)
    list_filter = (('status', TabsFilter), 'specialist', 'created_at')
    list_select_related = ('client', 'specialist')
    search_fields = (
        'id',
        'client__phone_number',
        'client__full_name',
        'specialist__phone_number',
        'address',
    )
    search_hint = 'Raqami, mijoz ismi yoki telefoni'
    autocomplete_fields = ('client', 'specialist')
    radio_fields = {'status': admin.HORIZONTAL}
    readonly_fields = ('client_phone', 'total', 'created_at', 'updated_at')
    inlines = [OrderItemInline]

    fieldsets = (
        ('Holati', {'classes': ('state',), 'fields': ('status',)}),
        (
            'Mijoz va bajarish',
            {
                'classes': ('side',),
                'fields': (
                    'client',
                    'client_phone',
                    'specialist',
                    'scheduled_at',
                    'total',
                    'created_at',
                    'updated_at',
                ),
            },
        ),
        ('Manzil va izoh', {'fields': ('address', 'comment', 'attachment')}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('items__item')

    @admin.display(description='Buyurtma', ordering='-created_at')
    def number(self, obj):
        return format_html('<b>№{}</b><small>{}</small>', obj.pk, when(obj.created_at))

    @admin.display(description='Mijoz', ordering='client__full_name')
    def client_info(self, obj):
        return format_html(
            '<b>{}</b><small>{}</small>',
            obj.client.full_name or 'Ismi kiritilmagan',
            phone_link(obj.client.phone_number),
        )

    @admin.display(description='Tarkibi')
    def contents(self, obj):
        return order_summary(obj) or 'Tarkibi kiritilmagan'

    @admin.display(description='Holati', ordering='status')
    def state(self, obj):
        usta = ''
        if obj.specialist:
            usta = format_html(
                '<small>Usta: {}</small>',
                obj.specialist.full_name or obj.specialist.phone_number,
            )
        return format_html('{}{}', status_badge(obj), usta)

    @admin.display(description='Summa', ordering='total_price')
    def total(self, obj):
        return som(obj.total_price)

    @admin.display(description='Telefoni')
    def client_phone(self, obj):
        return phone_link(obj.client.phone_number) if obj.pk else 'Mijoz tanlangach chiqadi'

    def save_related(self, request, form, formsets, change):
        """Admin panelda OrderItem lar saqlangach, Order.total_price ni avtomatik yangilaydi."""
        super().save_related(request, form, formsets, change)
        form.instance.recalculate_total(save=True)
