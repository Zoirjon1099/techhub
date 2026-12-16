from collections import Counter

from django import forms
from django.contrib import admin, messages
from django.forms import BaseInlineFormSet
from django.utils.html import format_html

from apps.backoffice.admin import TabsFilter, TechHubModelAdmin
from apps.backoffice.formats import (
    order_summary,
    payment_badge,
    payment_note,
    phone_link,
    som,
    status_badge,
    when,
)
from apps.backoffice.widgets import MoneyInput

from . import stock
from .models import Order, OrderItem


class OrderForm(forms.ModelForm):
    """`pay` ni "To'lov" bo'limidagi tugmalar yuboradi: to'lov usuli yoki 'undo'."""

    pay = forms.ChoiceField(
        label="To'lov",
        choices=(*Order.PaymentMethod.choices, ('undo', 'Bekor qilish')),
        required=False,
    )

    def clean(self):
        data = super().clean()
        choice = data.get('pay')
        order = self.instance
        if choice == 'undo':
            order.mark_unpaid()
        elif choice and not order.is_paid:
            # order.status hali bazadagi holat: sahifa ochiq turganda mijoz bekor qilgan bo'lishi mumkin
            if Order.Status.CANCELLED in (order.status, data.get('status')):
                raise forms.ValidationError(
                    "Bu buyurtma bekor qilingan, to'lov qabul qilinmadi. "
                    "Avval holatini o'zgartirib saqlang, keyin to'lovni belgilang."
                )
            order.status = data.get('status', order.status)
            order.mark_paid(choice)
            data['status'] = order.status
        return data


class OrderItemFormSet(BaseInlineFormSet):
    """Ombordagidan yoki boshqa mijozlardan ortganidan ko'p mahsulot olinishiga yo'l qo'ymaydi."""

    def clean(self):
        super().clean()
        order = self.instance  # formadagi yangi holat va to'lov bilan, bazada esa hali eskisi turadi
        if any(self.errors) or not (order.takes_stock or order.holds_stock):
            return
        rows = {
            form.instance.item_id: form
            for form in self.forms
            if form.instance.item_id and form not in self.deleted_forms
        }
        before = stock.claim(order.pk)
        products = stock.lock(rows)
        wanted = Counter({item.pk: rows[item.pk].instance.quantity for item in products})
        short = stock.lacking(products, order.pk, before, stock.share(order, wanted))
        for item_id, limit in short.items():
            rows[item_id].add_error(
                'quantity',
                f"Omborda yetarli emas, ko'pi bilan {limit} dona." if limit else 'Omborda qolmagan.',
            )


class PaymentFilter(admin.SimpleListFilter):
    title = "To'lov"
    parameter_name = 'payment'

    def lookups(self, request, model_admin):
        return (('paid', "To'langan"), ('unpaid', "To'lanmagan"))

    def queryset(self, request, queryset):
        if self.value() in ('paid', 'unpaid'):
            return queryset.filter(paid_at__isnull=self.value() == 'unpaid')
        return queryset


class OrderItemInline(admin.TabularInline):
    """Buyurtma sahifasi ichida uning tarkibidagi tovar/xizmatlarni jadval sifatida ko'rsatadi."""

    model = OrderItem
    formset = OrderItemFormSet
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
    form = OrderForm
    list_display = ('number', 'client_info', 'contents', 'state', 'total')
    list_display_links = ('number',)
    list_filter = (('status', TabsFilter), PaymentFilter, 'specialist', 'created_at')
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
    readonly_fields = ('payment', 'client_phone', 'total', 'created_at', 'updated_at')
    inlines = [OrderItemInline]

    fieldsets = (
        ('Holati', {'classes': ('state',), 'fields': ('status',)}),
        ("To'lov", {'classes': ('pay',), 'fields': ('payment',)}),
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

    def get_object(self, request, object_id, from_field=None):
        order = super().get_object(request, object_id, from_field)
        if order and request.method == 'POST':
            # Qulflab qayta o'qiladi: shu payt qabul qilingan to'lov eski nusxa bilan o'chib ketmasin
            stock.claim(order.pk)
            order = super().get_object(request, object_id, from_field)
        return order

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
        return format_html('{} {}{}', status_badge(obj), payment_badge(obj), usta)

    @admin.display(description='Summa', ordering='total_price')
    def total(self, obj):
        return som(obj.total_price)

    @admin.display(description="To'lov")
    def payment(self, obj):
        # Xatodan keyin formadagi nusxa o'zgargan bo'ladi, shuning uchun saqlangani o'qiladi
        order = Order.objects.filter(pk=obj.pk).first()
        if order is None:
            return "Buyurtma saqlangandan keyin shu yerda to'lovni qabul qilasiz."
        if order.is_paid:
            return format_html(
                '<p class="pay__now">{} <b>{}</b> <span>{}</span></p>'
                '<button type="button" class="pay__undo" data-pay="undo">To\'lovni bekor qilish</button>',
                payment_badge(order), som(order.total_price), payment_note(order),
            )
        if order.status == Order.Status.CANCELLED:
            return "Buyurtma bekor qilingan, to'lov qabul qilinmagan."
        return format_html(
            '<p class="pay__now">{} <b>{}</b></p>'
            '<p class="pay__hint">Pul haqiqatan kelganini tekshirib, keyin bosing. '
            'Mahsulotlar shundan keyin ombordan ayriladi.</p>'
            '<div class="pay__btns">'
            '<button type="button" data-pay="cash">Naqd pul qabul qilindi</button>'
            '<button type="button" data-pay="card">Kartaga pul tushdi</button></div>',
            payment_badge(order), som(order.total_price),
        )

    @admin.display(description='Telefoni')
    def client_phone(self, obj):
        return phone_link(obj.client.phone_number) if obj.pk else 'Mijoz tanlangach chiqadi'

    def save_model(self, request, obj, form, change):
        obj.claim_before = stock.claim(obj.pk)
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        """OrderItem lar saqlangach, umumiy summani va ombor qoldig'ini yangilaydi."""
        super().save_related(request, form, formsets, change)
        order = form.instance
        old_total = order.total_price
        order.recalculate_total(save=True)
        moves = stock.settle(order.claim_before, order.pk)
        for text, rows in (
            ('Ombordan olindi', [(move.name, move.sold) for move in moves if move.sold > 0]),
            ('Omborga qaytdi', [(move.name, -move.sold) for move in moves if move.sold < 0]),
            ('Band qilindi', [(move.name, move.held) for move in moves if move.held > 0]),
            (
                'Band olib tashlandi',
                [(move.name, -move.held) for move in moves if move.held < 0 and not move.sold],
            ),
        ):
            if rows:
                listed = ', '.join(f'{name} × {count}' for name, count in rows)
                self.message_user(request, f'{text}: {listed}')

        if not order.is_paid or form.cleaned_data.get('pay'):
            return
        if order.status == Order.Status.CANCELLED and 'status' in form.changed_data:
            self.message_user(
                request,
                f"Bu buyurtma to'langan edi. Mijozga {som(order.total_price)} qaytarishni unutmang.",
                messages.WARNING,
            )
        elif order.total_price != old_total:
            self.message_user(
                request,
                f"To'langan buyurtma summasi o'zgardi: {som(old_total)} edi, "
                f'{som(order.total_price)} bo\'ldi. Farqini mijoz bilan hisob-kitob qiling.',
                messages.WARNING,
            )
