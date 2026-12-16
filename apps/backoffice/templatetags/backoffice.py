from django import template
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.menu.models import Category, Item
from apps.orders.models import Order

from ..dashboard import build_dashboard
from ..formats import WEEKDAYS, day_label, payment_badge, status_badge, when

register = template.Library()

# Kundalik bo'limlar: model, menyudagi nomi, telefondagi qisqa nomi, ikonka
MAIN_SECTIONS = (
    (Order, 'Buyurtmalar', 'Buyurtma', 'orders'),
    (Item, 'Mahsulotlar', 'Mahsulot', 'items'),
    (Category, 'Kategoriyalar', 'Kategoriya', 'categories'),
    (User, 'Foydalanuvchilar', 'Odamlar', 'users'),
)
SECTION_TITLES = {model: title for model, title, _, _ in MAIN_SECTIONS}


@register.inclusion_tag('backoffice/nav.html', takes_context=True)
def backoffice_nav(context):
    request = context['request']
    allowed = {
        model['model']: model
        for app in context.get('available_apps') or []
        for model in app['models']
        if model.get('admin_url')
    }
    home = reverse('admin:index')
    links = [
        {
            'title': 'Bosh sahifa',
            'short': 'Bosh',
            'icon': 'home',
            'url': home,
            'active': request.path == home,
        }
    ]
    for model, title, short, icon in MAIN_SECTIONS:
        entry = allowed.pop(model, None)
        if entry is None:
            continue
        link = {
            'title': title,
            'short': short,
            'icon': icon,
            'url': entry['admin_url'],
            'active': request.path.startswith(entry['admin_url']),
        }
        if model is Order:
            link['badge'] = Order.objects.filter(status=Order.Status.NEW).count()
        links.append(link)
    return {'links': links}


@register.simple_tag(takes_context=True)
def backoffice_extra_sections(context):
    """Kam ishlatiladigan bo'limlar (guruhlar, tokenlar) hisob menyusida turadi."""
    main = {model for model, *_ in MAIN_SECTIONS}
    return [
        {'title': model['name'], 'url': model['admin_url']}
        for app in context.get('available_apps') or []
        for model in app['models']
        if model.get('admin_url') and model['model'] not in main
    ]


@register.simple_tag(takes_context=True)
def backoffice_dashboard(context):
    return build_dashboard(context['request'].user)


@register.simple_tag
def backoffice_today():
    today = timezone.localdate()
    return f'{day_label(today)}, {WEEKDAYS[today.weekday()]}'


@register.simple_tag
def section_title(opts):
    """Ro'yxat sarlavhasi menyudagi nom bilan bir xil bo'ladi."""
    return SECTION_TITLES.get(opts.model, str(opts.verbose_name_plural).capitalize())


@register.simple_tag
def object_title(opts, original=None):
    if original is None:
        return f'Yangi {str(opts.verbose_name).lower()}'
    if isinstance(original, Order):
        return f'Buyurtma №{original.pk}'
    if isinstance(original, User):
        return original.full_name or original.phone_number
    return getattr(original, 'name', None) or str(original)


@register.simple_tag
def order_receipt_url(original):
    if not isinstance(original, Order):
        return ''
    try:
        return reverse('order-receipt', args=[original.pk])
    except NoReverseMatch:
        return ''


@register.filter
def is_order(value):
    return isinstance(value, Order)


register.filter('when', when)
register.filter('status_badge', status_badge)
register.filter('payment_badge', payment_badge)


@register.filter
def initial(user):
    return (user.full_name or user.phone_number.removeprefix('+998') or '?')[0].upper()
