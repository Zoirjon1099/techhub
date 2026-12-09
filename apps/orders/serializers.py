import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import QueryDict
from rest_framework import serializers

from apps.accounts.validators import validate_image_file
from apps.menu.models import Item
from .models import Order, OrderItem

User = get_user_model()


class OrderItemReadSerializer(serializers.ModelSerializer):
    """Buyurtma ichidagi har bir mahsulot/xizmat qatorini o'qish uchun serializer."""

    item_name = serializers.CharField(source='item.name', read_only=True)
    item_type = serializers.CharField(source='item.item_type', read_only=True)
    item_image = serializers.ImageField(source='item.image', read_only=True)
    subtotal = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = OrderItem
        fields = (
            'id',
            'item',
            'item_name',
            'item_type',
            'item_image',
            'quantity',
            'unit_price',
            'subtotal',
        )


class OrderItemCreateSerializer(serializers.Serializer):
    """Buyurtma yaratishda mijoz yuboradigan bitta savatcha elementi.

    DIQQAT: unit_price bu yerda qasddan YO'Q — narx faqat serverda bazadan olinadi!
    """

    item = serializers.PrimaryKeyRelatedField(queryset=Item.objects.all())
    quantity = serializers.IntegerField(min_value=1, max_value=100)


class OrderReadSerializer(serializers.ModelSerializer):
    """Buyurtmaning barcha tafsilotlarini (ichidagi elementlar bilan) qaytaruvchi serializer."""

    client_name = serializers.CharField(source='client.full_name', read_only=True)
    client_phone = serializers.CharField(source='client.phone_number', read_only=True)
    specialist_name = serializers.CharField(
        source='specialist.full_name',
        read_only=True,
        default=None,
    )
    specialist_phone = serializers.CharField(
        source='specialist.phone_number',
        read_only=True,
        default=None,
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True,
    )
    items = OrderItemReadSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = (
            'id',
            'client',
            'client_name',
            'client_phone',
            'specialist',
            'specialist_name',
            'specialist_phone',
            'status',
            'status_display',
            'scheduled_at',
            'total_price',
            'address',
            'comment',
            'attachment',
            'items',
            'created_at',
            'updated_at',
        )


class OrderCreateSerializer(serializers.ModelSerializer):
    """Nested buyurtma yaratish serializeri (rasm validatsiyasi + serverda narx + stock)."""

    items = OrderItemCreateSerializer(many=True, write_only=True)

    class Meta:
        model = Order
        fields = (
            'id',
            'scheduled_at',
            'address',
            'comment',
            'attachment',
            'items',
        )
        read_only_fields = ('id',)

    def validate_attachment(self, value):
        return validate_image_file(value)

    def to_internal_value(self, data):
        """multipart/form-data da `items` JSON matn bo'lib keladi — uni ro'yxatga o'giramiz."""
        if isinstance(data, QueryDict):
            plain_data = data.dict()
            raw_items = plain_data.get('items')
            if isinstance(raw_items, str):
                try:
                    plain_data['items'] = json.loads(raw_items)
                except (TypeError, ValueError):
                    raise serializers.ValidationError(
                        {
                            'items': "Buyurtma elementlari to'g'ri JSON ro'yxat formatida bo'lishi kerak."
                        }
                    )
            return super().to_internal_value(plain_data)
        return super().to_internal_value(data)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError(
                "Buyurtmada kamida bitta mahsulot yoki xizmat bo'lishi shart."
            )

        seen_ids = set()
        for entry in value:
            item_id = entry['item'].id
            if item_id in seen_ids:
                raise serializers.ValidationError(
                    "Bitta buyurtmada aynan bir xil mahsulotni takroran yubormang; uning sonini (quantity) oshiring."
                )
            seen_ids.add(item_id)

        return value

    def create(self, validated_data):
        items_payload = validated_data.pop('items')
        request = self.context['request']
        client = request.user

        item_ids = [entry['item'].id for entry in items_payload]

        with transaction.atomic():
            locked_items = {
                item.id: item
                for item in Item.objects.select_for_update().filter(id__in=item_ids)
            }

            total_price = Decimal('0.00')
            order_items_to_create = []

            for entry in items_payload:
                item_obj = locked_items.get(entry['item'].id)
                quantity = entry['quantity']

                if item_obj is None:
                    raise serializers.ValidationError(
                        {'items': f"ID={entry['item'].id} mahsulot topilmadi."}
                    )

                if not item_obj.is_available:
                    raise serializers.ValidationError(
                        {'items': f"'{item_obj.name}' hozircha sotuvda mavjud emas."}
                    )

                if item_obj.item_type == Item.ItemType.PRODUCT:
                    if item_obj.stock_quantity < quantity:
                        raise serializers.ValidationError(
                            {
                                'items': (
                                    f"'{item_obj.name}' uchun omborda yetarli qoldiq yo'q. "
                                    f"Mavjud: {item_obj.stock_quantity} dona, so'ralgan: {quantity} dona."
                                )
                            }
                        )
                    item_obj.stock_quantity -= quantity
                    item_obj.save(update_fields=['stock_quantity', 'updated_at'])

                unit_price = item_obj.price
                total_price += unit_price * quantity

                order_items_to_create.append(
                    OrderItem(
                        item=item_obj,
                        quantity=quantity,
                        unit_price=unit_price,
                    )
                )

            order = Order.objects.create(
                client=client,
                status=Order.Status.NEW,
                total_price=total_price,
                **validated_data,
            )

            for order_item in order_items_to_create:
                order_item.order = order

            OrderItem.objects.bulk_create(order_items_to_create)

        return order


class OrderUpdateSerializer(serializers.ModelSerializer):
    """Buyurtma holatini, biriktirilgan ustani va manzil/vaqt ma'lumotlarini yangilash serializeri."""

    specialist = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.SPECIALIST, is_active=True),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Order
        fields = (
            'status',
            'specialist',
            'scheduled_at',
            'address',
            'comment',
        )

    def validate(self, attrs):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if user and user.role == User.Role.SPECIALIST:
            forbidden_fields = set(attrs.keys()) - {'status'}
            if forbidden_fields:
                raise serializers.ValidationError(
                    {
                        'detail': (
                            "Usta faqat buyurtma holatini (status) o'zgartira oladi. "
                            f"Ruxsat etilmagan maydonlar: {', '.join(sorted(forbidden_fields))}."
                        )
                    }
                )

            new_status = attrs.get('status')
            allowed_specialist_statuses = {
                Order.Status.IN_PROGRESS,
                Order.Status.COMPLETED,
            }
            if new_status not in allowed_specialist_statuses:
                raise serializers.ValidationError(
                    {
                        'status': (
                            "Usta buyurtma holatini faqat 'in_progress' (Jarayonda) "
                            "yoki 'completed' (Yakunlangan) ga o'tkaza oladi."
                        )
                    }
                )

            if self.instance and self.instance.status == Order.Status.CANCELLED:
                raise serializers.ValidationError(
                    {'status': "Bekor qilingan buyurtmani usta qayta ishga tushira olmaydi."}
                )

        return attrs

    def update(self, instance, validated_data):
        old_status = instance.status
        new_status = validated_data.get('status', old_status)

        with transaction.atomic():
            if (
                old_status != Order.Status.CANCELLED
                and new_status == Order.Status.CANCELLED
            ):
                product_order_items = instance.items.select_related('item').filter(
                    item__item_type=Item.ItemType.PRODUCT
                )
                item_ids = [oi.item_id for oi in product_order_items]
                locked_items = {
                    item.id: item
                    for item in Item.objects.select_for_update().filter(id__in=item_ids)
                }
                for oi in product_order_items:
                    product = locked_items.get(oi.item_id)
                    if product:
                        product.stock_quantity += oi.quantity
                        product.save(update_fields=['stock_quantity', 'updated_at'])

            return super().update(instance, validated_data)
