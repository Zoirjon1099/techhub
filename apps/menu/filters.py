import django_filters

from .models import Item


class ItemFilter(django_filters.FilterSet):
    """Katalog elementlarini ko'p mezonli filtrlash (django-filter)."""

    category = django_filters.NumberFilter(field_name='category_id')
    category_slug = django_filters.CharFilter(
        field_name='category__slug',
        lookup_expr='iexact',
    )
    item_type = django_filters.ChoiceFilter(choices=Item.ItemType.choices)
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    is_available = django_filters.BooleanFilter(field_name='is_available')

    class Meta:
        model = Item
        fields = (
            'category',
            'category_slug',
            'item_type',
            'min_price',
            'max_price',
            'is_available',
        )
