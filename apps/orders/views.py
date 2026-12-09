from django.db import transaction
from django.http import FileResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from apps.accounts.models import User
from apps.accounts.permissions import (
    IsAdmin,
    IsAssignedSpecialist,
    IsManager,
    IsOwnerOrStaff,
)
from apps.menu.models import Item
from apps.menu.pagination import StandardResultsSetPagination
from .filters import OrderFilter
from .models import Order
from .pdf_utils import generate_order_receipt_pdf
from .serializers import (
    OrderCreateSerializer,
    OrderReadSerializer,
    OrderUpdateSerializer,
)


class OrderViewSet(viewsets.ModelViewSet):
    """Buyurtmalar va ta'mirlash arizalari bo'yicha to'liq himoyalangan ViewSet."""

    parser_classes = (JSONParser, MultiPartParser, FormParser)
    pagination_class = StandardResultsSetPagination
    throttle_classes = (UserRateThrottle,)
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_class = OrderFilter
    search_fields = ('address', 'comment', 'client__phone_number', 'client__full_name')
    ordering_fields = ('created_at', 'total_price', 'scheduled_at')
    ordering = ('-created_at',)

    def get_queryset(self):
        # Swagger/OpenAPI hujjat generatsiyasi paytida AnonymousUser xatosining oldini oladi
        if getattr(self, 'swagger_fake_view', False):
            return Order.objects.none()

        user = self.request.user
        base_queryset = (
            Order.objects.select_related('client', 'specialist')
            .prefetch_related('items__item')
            .order_by('-created_at')
        )

        if not user or not user.is_authenticated:
            return Order.objects.none()

        # 1. Admin va Menejer barcha buyurtmalarni ko'radi
        if user.is_superuser or user.role in (User.Role.ADMIN, User.Role.MANAGER):
            return base_queryset

        # 2. Usta FAQAT o'ziga biriktirilgan buyurtmalarni ko'radi (IDOR himoyasi)
        if user.role == User.Role.SPECIALIST:
            return base_queryset.filter(specialist=user)

        # 3. Mijoz FAQAT o'z buyurtmalarini ko'radi (IDOR himoyasi)
        return base_queryset.filter(client=user)

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.IsAuthenticated()]

        if self.action in ('update', 'partial_update'):
            return [
                permissions.IsAuthenticated(),
                (IsAdmin | IsManager | IsAssignedSpecialist)(),
            ]

        if self.action == 'destroy':
            return [permissions.IsAuthenticated(), IsAdmin()]

        if self.action == 'cancel':
            return [permissions.IsAuthenticated(), IsOwnerOrStaff()]

        # list, retrieve va receipt (PDF chek): egasi, biriktirilgan usta yoki Admin/Menejer
        return [
            permissions.IsAuthenticated(),
            (IsOwnerOrStaff | IsAssignedSpecialist)(),
        ]

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        if self.action in ('update', 'partial_update'):
            return OrderUpdateSerializer
        return OrderReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()

        read_serializer = OrderReadSerializer(order, context={'request': request})
        headers = self.get_success_headers(read_serializer.data)
        return Response(
            read_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        updated_order = serializer.save()

        read_serializer = OrderReadSerializer(updated_order, context={'request': request})
        return Response(read_serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        """Mijozga o'zining hali tasdiqlanmagan ('new') buyurtmasini bekor qilish imkonini beradi."""
        order = self.get_object()
        user = request.user

        if order.status == Order.Status.CANCELLED:
            return Response(
                {'detail': 'Bu buyurtma allaqachon bekor qilingan.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if order.status == Order.Status.COMPLETED:
            return Response(
                {'detail': "Yakunlangan buyurtmani bekor qilib bo'lmaydi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if (
            not user.is_superuser
            and user.role not in (User.Role.ADMIN, User.Role.MANAGER)
            and order.status != Order.Status.NEW
        ):
            return Response(
                {
                    'detail': (
                        "Buyurtma tasdiqlangan yoki jarayonga o'tgan. "
                        "Bekor qilish uchun menejerga murojaat qiling."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            product_order_items = order.items.select_related('item').filter(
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

            order.status = Order.Status.CANCELLED
            order.save(update_fields=['status', 'updated_at'])

        read_serializer = OrderReadSerializer(order, context={'request': request})
        return Response(read_serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='receipt')
    def receipt(self, request, pk=None):
        """Buyurtma bo'yicha rasmiy PDF kvitansiyani faqat ruxsatli foydalanuvchiga yuklab beradi."""
        order = self.get_object()
        pdf_buffer = generate_order_receipt_pdf(order)
        filename = f"techhub_chek_{order.id}.pdf"
        return FileResponse(
            pdf_buffer,
            as_attachment=True,
            filename=filename,
            content_type='application/pdf',
        )
