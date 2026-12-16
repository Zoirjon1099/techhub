from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from apps.backoffice.admin import TechHubModelAdmin
from apps.backoffice.dashboard import LOW_STOCK
from apps.orders import stock

from .models import Category, Item


@admin.register(Category)
class CategoryAdmin(TechHubModelAdmin):
    list_display = ('name', 'items_count', 'is_active')
    list_display_links = ('name',)
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    search_hint = 'Kategoriya nomi'
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active',)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(items_total=Count('items'))

    @admin.display(description='Mahsulotlar soni', ordering='items_total')
    def items_count(self, obj):
        return obj.items_total


@admin.register(Item)
class ItemAdmin(TechHubModelAdmin):
    list_display = ('image', 'title', 'price', 'stock_quantity', 'is_available')
    list_display_links = ('title',)
    list_editable = ('image', 'price', 'stock_quantity', 'is_available')
    list_filter = ('category', 'item_type', 'is_available')
    list_select_related = ('category',)
    search_fields = ('name', 'description', 'category__name')
    search_hint = 'Mahsulot nomi, kategoriya'
    autocomplete_fields = ('category',)
    money_fields = ('price',)

    fieldsets = (
        ('Mahsulot', {'fields': ('name', 'category', 'item_type', 'description')}),
        (
            'Rasm va savdo',
            {'classes': ('side',), 'fields': ('image', 'price', 'stock_quantity', 'is_available')},
        ),
    )

    def get_queryset(self, request):
        return stock.with_held(super().get_queryset(request))

    @admin.display(description='Nomi', ordering='name')
    def title(self, obj):
        free = stock.free(obj)
        if obj.item_type == Item.ItemType.SERVICE:
            note = format_html('<i class="left left--service">{}</i>', 'xizmat')
        elif free == 0:
            note = format_html('<i class="left left--none">{}</i>', 'tugagan')
        elif free <= LOW_STOCK:
            note = format_html('<i class="left">{} dona qoldi</i>', free)
        else:
            note = ''
        if obj.item_type == Item.ItemType.PRODUCT and obj.held:
            note = format_html('{} <i class="left left--held">{} tasi band</i>', note, obj.held)
        return format_html('<b>{}</b><small>{}{}</small>', obj.name, obj.category.name, note)
