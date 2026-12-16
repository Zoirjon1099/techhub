from django.db.models import Count
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from apps.accounts.permissions import IsAdminOrManagerOrReadOnly
from apps.orders import stock
from .filters import ItemFilter
from .models import Category, Item
from .pagination import StandardResultsSetPagination
from .serializers import CategorySerializer, ItemSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    """Kategoriyalar bo'yicha CRUD ViewSet (qidiruv va faol filtri bilan)."""

    serializer_class = CategorySerializer
    permission_classes = (IsAdminOrManagerOrReadOnly,)
    throttle_classes = (AnonRateThrottle, UserRateThrottle)
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ('is_active',)
    search_fields = ('name', 'slug')
    ordering_fields = ('name', 'created_at')
    ordering = ('name',)
    pagination_class = None

    def get_queryset(self):
        return (
            Category.objects.annotate(items_count=Count('items'))
            .order_by('name')
        )


class ItemViewSet(viewsets.ModelViewSet):
    """Gadjetlar va ta'mirlash xizmatlari bo'yicha to'liq filtrlangan CRUD ViewSet."""

    serializer_class = ItemSerializer
    permission_classes = (IsAdminOrManagerOrReadOnly,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)
    pagination_class = StandardResultsSetPagination
    throttle_classes = (AnonRateThrottle, UserRateThrottle)
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_class = ItemFilter
    search_fields = ('name', 'description', 'category__name')
    ordering_fields = ('price', 'created_at', 'name', 'stock_quantity')
    ordering = ('-created_at',)

    def get_queryset(self):
        return stock.with_held(Item.objects.select_related('category')).order_by('-created_at')
