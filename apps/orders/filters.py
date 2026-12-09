import django_filters

from .models import Order


class OrderFilter(django_filters.FilterSet):
    """Buyurtmalarni holat, usta va sana bo'yicha filtrlash."""

    status = django_filters.ChoiceFilter(choices=Order.Status.choices)
    specialist = django_filters.NumberFilter(field_name='specialist_id')
    created_after = django_filters.DateFilter(
        field_name='created_at__date',
        lookup_expr='gte',
    )
    created_before = django_filters.DateFilter(
        field_name='created_at__date',
        lookup_expr='lte',
    )

    class Meta:
        model = Order
        fields = ('status', 'specialist', 'created_after', 'created_before')
