from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Item


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'slug', 'is_active', 'items_count', 'created_at')
    list_display_links = ('id', 'name')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active',)

    @admin.display(description='Elementlar soni')
    def items_count(self, obj):
        return obj.items.count()


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'image_preview',
        'name',
        'category',
        'item_type',
        'price',
        'stock_quantity',
        'is_available',
    )
    list_display_links = ('id', 'name')
    list_filter = ('item_type', 'category', 'is_available', 'created_at')
    search_fields = ('name', 'description', 'category__name')
    list_editable = ('price', 'stock_quantity', 'is_available')
    autocomplete_fields = ('category',)
    readonly_fields = ('image_preview', 'created_at', 'updated_at')

    @admin.display(description='Rasm')
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width:48px;height:48px;border-radius:8px;object-fit:cover;" />',
                obj.image.url,
            )
        return 'Rasmsiz'
