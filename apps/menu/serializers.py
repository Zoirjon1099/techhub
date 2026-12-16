from rest_framework import serializers

from apps.accounts.validators import validate_image_file
from apps.orders import stock
from .models import Category, Item


class CategorySerializer(serializers.ModelSerializer):
    """Kategoriyalarni ko'rsatish va boshqarish uchun serializer."""

    items_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = (
            'id',
            'name',
            'slug',
            'is_active',
            'items_count',
            'created_at',
        )
        read_only_fields = ('id', 'created_at')


class ItemSerializer(serializers.ModelSerializer):
    """Mahsulotlar (gadjetlar) va ta'mirlash xizmatlari uchun serializer."""

    category_name = serializers.CharField(source='category.name', read_only=True)
    item_type_display = serializers.CharField(
        source='get_item_type_display',
        read_only=True,
    )
    available_quantity = serializers.SerializerMethodField(
        help_text="Yangi mijoz olishi mumkin bo'lgan soni: ombordagidan band qilinganlari ayrilgan."
    )

    class Meta:
        model = Item
        fields = (
            'id',
            'category',
            'category_name',
            'item_type',
            'item_type_display',
            'name',
            'description',
            'price',
            'stock_quantity',
            'available_quantity',
            'image',
            'is_available',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_available_quantity(self, item) -> int:
        return stock.free(item)

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Narx 0 so'mdan katta bo'lishi shart.")
        return value

    def validate_image(self, value):
        return validate_image_file(value)

    def validate(self, attrs):
        item_type = attrs.get(
            'item_type',
            self.instance.item_type if self.instance else Item.ItemType.PRODUCT,
        )
        stock_quantity = attrs.get(
            'stock_quantity',
            self.instance.stock_quantity if self.instance else 0,
        )

        if item_type == Item.ItemType.SERVICE:
            attrs['stock_quantity'] = 0
        elif stock_quantity < 0:
            raise serializers.ValidationError(
                {'stock_quantity': "Ombor qoldig'i manfiy bo'lishi mumkin emas."}
            )

        return attrs
