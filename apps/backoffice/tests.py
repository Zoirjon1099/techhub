"""Boshqaruv paneli: sahifalar ochilishi, bosh sahifa hisob-kitobi, ro'yxatda tahrirlash."""

import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path

from django.contrib import admin
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.menu.models import Category, Item
from apps.orders import stock
from apps.orders.models import Order, OrderItem

from .dashboard import build_dashboard
from .formats import group_digits
from .management.commands.compile_uz import LOCALE, build_mo, read_po
from .widgets import MoneyInput

MEDIA = tempfile.mkdtemp(prefix='techhub-test-')


def tearDownModule():
    shutil.rmtree(MEDIA, ignore_errors=True)


def picture(name='rasm.png'):
    out = BytesIO()
    Image.new('RGB', (8, 8), 'teal').save(out, 'PNG')
    return SimpleUploadedFile(name, out.getvalue(), 'image/png')


class MoneyInputTests(SimpleTestCase):
    def read(self, text):
        return MoneyInput().value_from_datadict({'price': text}, {}, 'price')

    def test_grouped_numbers_are_accepted(self):
        for text in ('5739000', '5 739 000', '5\xa0739\xa0000', '5,739,000', '5.739.000'):
            self.assertEqual(self.read(text), '5739000', text)

    def test_decimals_stay_decimals(self):
        self.assertEqual(self.read('125 999,50'), '125999.50')
        self.assertEqual(self.read('125999.50'), '125999.50')

    def test_shown_grouped(self):
        self.assertEqual(MoneyInput().format_value(Decimal('5739000.00')), '5\xa0739\xa0000')
        self.assertEqual(group_digits(Decimal('1250.5')), '1\xa0250,50')
        self.assertEqual(MoneyInput().format_value('abc'), 'abc')


class TranslationTests(SimpleTestCase):
    def test_compiled_files_match_sources(self):
        for source in LOCALE.glob('*.po'):
            built = build_mo(read_po(source.read_text(encoding='utf-8')))
            self.assertEqual(
                source.with_suffix('.mo').read_bytes(), built, f'{source.name}: compile_uz ni ishga tushiring'
            )


class PanelData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(
            phone_number='+998900000001', full_name='Boshliq', password='Sinov-parol-1'
        )
        cls.client_user = User.objects.create_user(
            phone_number='+998900000002', full_name='Mijoz Sinov', password='Sinov-parol-1'
        )
        cls.category = Category.objects.create(name='Telefon')
        cls.phone = Item.objects.create(
            name='Sinov telefon', category=cls.category, price=1000000, stock_quantity=2
        )
        cls.repair = Item.objects.create(
            name='Ekran almashtirish', category=cls.category, price=300000,
            stock_quantity=0, item_type=Item.ItemType.SERVICE,
        )

    @classmethod
    def make_order(cls, status=Order.Status.NEW, quantity=1, days_ago=0, paid=False):
        order = Order.objects.create(client=cls.client_user, status=status, address='Toshkent')
        if paid:
            Order.objects.filter(pk=order.pk).update(
                paid_at=timezone.now() - timedelta(days=days_ago), payment_method='cash'
            )
            order.refresh_from_db()
        OrderItem.objects.create(
            order=order, item=cls.phone, quantity=quantity, unit_price=cls.phone.price
        )
        order.recalculate_total()
        if days_ago:
            Order.objects.filter(pk=order.pk).update(
                created_at=timezone.now() - timedelta(days=days_ago)
            )
        return order


class DashboardTests(PanelData):
    def test_only_paid_orders_are_sales(self):
        self.make_order(quantity=7)
        self.make_order(status=Order.Status.COMPLETED, quantity=6)
        self.make_order(status=Order.Status.CONFIRMED, paid=True)
        self.make_order(status=Order.Status.CANCELLED, quantity=5, paid=True)
        self.make_order(status=Order.Status.COMPLETED, quantity=2, days_ago=2, paid=True)
        self.make_order(status=Order.Status.COMPLETED, quantity=9, days_ago=8, paid=True)
        sales = build_dashboard(self.boss)['sales']
        self.assertEqual(sales['today']['total'], Decimal('1000000'))
        self.assertEqual(sales['today']['orders'], 1)
        self.assertEqual(sales['week'][4]['total'], Decimal('2000000'))
        self.assertEqual(sales['week_money'], "3\xa0000\xa0000\xa0so'm")
        self.assertEqual(len(sales['week']), 7)

    def test_oldest_waiting_order_comes_first(self):
        fresh = self.make_order()
        old = self.make_order(days_ago=3)
        self.make_order(status=Order.Status.CONFIRMED)
        data = build_dashboard(self.boss)
        self.assertEqual([row['id'] for row in data['new']['rows']], [old.pk, fresh.pk])
        self.assertEqual(data['work']['count'], 1)

    def test_services_are_never_low_on_stock(self):
        low = build_dashboard(self.boss)['low']
        self.assertEqual(low['rows'], [{'pk': self.phone.pk, 'name': 'Sinov telefon', 'free': 2}])

    def test_held_products_run_low(self):
        Item.objects.filter(pk=self.phone.pk).update(stock_quantity=9)
        self.assertEqual(build_dashboard(self.boss)['low']['count'], 0)
        self.make_order(status=Order.Status.CONFIRMED, quantity=8)
        self.assertEqual(build_dashboard(self.boss)['low']['rows'][0]['free'], 1)
        self.client.force_login(self.boss)
        page = self.client.get(reverse('admin:menu_item_changelist'))
        self.assertContains(page, '1 dona qoldi')
        self.assertContains(page, '8 tasi band')

    def test_staff_see_only_what_they_may(self):
        staff = User.objects.create_user(
            phone_number='+998900000003', full_name='Xodim', password='Sinov-parol-1', is_staff=True
        )
        self.assertEqual(build_dashboard(staff), {})
        self.client.force_login(staff)
        page = self.client.get(reverse('admin:index'))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'Bugungi savdo')

        staff.user_permissions.add(Permission.objects.get(codename='view_item'))
        data = build_dashboard(User.objects.get(pk=staff.pk))
        self.assertIn('low', data)
        self.assertNotIn('sales', data)

    def test_empty_shop(self):
        Item.objects.all().delete()
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)


@override_settings(MEDIA_ROOT=MEDIA)
class PanelPagesTests(PanelData):
    def setUp(self):
        self.client.force_login(self.boss)

    def test_every_section_opens(self):
        order = self.make_order()
        samples = {Order: order, Item: self.phone, Category: self.category, User: self.client_user}
        for model, model_admin in admin.site._registry.items():
            base = f'admin:{model._meta.app_label}_{model._meta.model_name}'
            with self.subTest(model=base):
                self.assertEqual(self.client.get(reverse(f'{base}_changelist')).status_code, 200)
                sample = samples.get(model)
                if not sample:
                    continue
                self.assertEqual(self.client.get(reverse(f'{base}_add')).status_code, 200)
                for view in ('change', 'delete', 'history'):
                    page = self.client.get(reverse(f'{base}_{view}', args=[sample.pk]))
                    self.assertEqual(page.status_code, 200, view)

    def test_login_page(self):
        self.client.logout()
        page = self.client.get(reverse('admin:login'))
        self.assertContains(page, 'Telefon raqami')
        self.assertContains(page, 'backoffice/admin.css')
        page = self.client.post(
            reverse('admin:login'), {'username': '+998900000001', 'password': 'xato'}
        )
        self.assertContains(page, "Telefon raqami yoki parol noto&#x27;g&#x27;ri")
        page = self.client.post(
            reverse('admin:login'),
            {'username': '+998900000001', 'password': 'Sinov-parol-1', 'next': '/admin/'},
        )
        self.assertRedirects(page, reverse('admin:index'))

    def test_logout_page(self):
        page = self.client.post(reverse('admin:logout'))
        self.assertContains(page, 'Siz paneldan chiqdingiz')
        self.assertContains(page, 'Qayta kirish')

    def test_javascript_texts_are_uzbek(self):
        page = self.client.get(reverse('admin:jsi18n'))
        self.assertContains(page, 'tasi belgilandi')

    def test_clients_cannot_enter(self):
        self.client.force_login(self.client_user)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)

    def test_orders_are_filtered_by_status_tab(self):
        new, done = self.make_order(), self.make_order(status=Order.Status.COMPLETED)
        page = self.client.get(reverse('admin:orders_order_changelist'), {'status__exact': 'new'})
        self.assertEqual([row.pk for row in page.context['cl'].result_list], [new.pk])
        self.assertContains(page, 'st--new')
        self.assertNotContains(page, 'st--completed')

    def test_orders_are_filtered_by_payment(self):
        unpaid, paid = self.make_order(), self.make_order(paid=True)
        for value, order in (('unpaid', unpaid), ('paid', paid)):
            page = self.client.get(reverse('admin:orders_order_changelist'), {'payment': value})
            self.assertEqual([row.pk for row in page.context['cl'].result_list], [order.pk])

    def test_all_orders_in_work_link(self):
        self.make_order()
        rows = [self.make_order(status=s) for s in ('confirmed', 'in_progress')]
        page = self.client.get(
            reverse('admin:orders_order_changelist') + '?status__in=confirmed,in_progress'
        )
        self.assertEqual({row.pk for row in page.context['cl'].result_list}, {r.pk for r in rows})

    def test_name_is_escaped(self):
        User.objects.filter(pk=self.client_user.pk).update(full_name='<script>x</script>')
        self.make_order()
        for url in (reverse('admin:index'), reverse('admin:orders_order_changelist')):
            self.assertNotContains(self.client.get(url), '<script>x</script>')

    def post_list(self, **changes):
        rows = list(
            self.client.get(reverse('admin:menu_item_changelist')).context['cl'].result_list
        )
        data = {'form-TOTAL_FORMS': len(rows), 'form-INITIAL_FORMS': len(rows), '_save': 'Saqlash'}
        for i, item in enumerate(rows):
            data[f'form-{i}-id'] = item.pk
            data[f'form-{i}-price'] = group_digits(item.price)
            data[f'form-{i}-stock_quantity'] = item.stock_quantity
            data[f'form-{i}-is_available'] = 'on'
            if item.pk == self.phone.pk:
                data.update({f'form-{i}-{name}': value for name, value in changes.items()})
        return self.client.post(reverse('admin:menu_item_changelist'), data)

    def test_price_stock_and_picture_are_saved_from_the_list(self):
        page = self.post_list(price='1\xa0250\xa0000', stock_quantity='9', image=picture())
        self.assertEqual(page.status_code, 302)
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.price, Decimal('1250000'))
        self.assertEqual(self.phone.stock_quantity, 9)
        self.assertTrue(self.phone.image.name)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.price, Decimal('300000'))
        self.assertFalse(self.repair.image)

    def test_saving_the_list_keeps_the_picture(self):
        self.post_list(image=picture())
        self.phone.refresh_from_db()
        name = self.phone.image.name
        self.post_list(stock_quantity='4')
        self.phone.refresh_from_db()
        self.assertEqual((self.phone.image.name, self.phone.stock_quantity), (name, 4))

    def test_wrong_price_is_reported(self):
        page = self.post_list(price='arzon')
        self.assertContains(page, 'Raqam yozing.')
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.price, Decimal('1000000'))

    def test_order_form_updates_total_and_time(self):
        order = self.make_order()
        row = order.items.get()
        page = self.client.post(
            reverse('admin:orders_order_change', args=[order.pk]),
            {
                'status': 'in_progress', 'client': self.client_user.pk, 'specialist': '',
                'scheduled_at': '2026-12-20T15:30', 'address': 'Toshkent', 'comment': '',
                'items-TOTAL_FORMS': 1, 'items-INITIAL_FORMS': 1,
                'items-0-id': row.pk, 'items-0-order': order.pk, 'items-0-item': self.phone.pk,
                'items-0-quantity': 2, 'items-0-unit_price': '1 100 000',
            },
        )
        self.assertEqual(page.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.IN_PROGRESS)
        self.assertEqual(order.total_price, Decimal('2200000'))
        self.assertEqual(f'{timezone.localtime(order.scheduled_at):%d.%m %H:%M}', '20.12 15:30')

    def test_receipt_link_opens(self):
        order = self.make_order()
        page = self.client.get(reverse('admin:orders_order_change', args=[order.pk]))
        link = reverse('order-receipt', args=[order.pk])
        self.assertContains(page, link)
        self.assertEqual(self.client.get(link).status_code, 200)

    def test_new_user_can_be_created(self):
        page = self.client.post(
            reverse('admin:accounts_user_add'),
            {
                'phone_number': '+998900000009', 'full_name': 'Yangi Usta', 'role': 'specialist',
                'password1': 'Sinov-parol-1', 'password2': 'Sinov-parol-1',
            },
        )
        self.assertEqual(page.status_code, 302)
        self.assertTrue(User.objects.filter(phone_number='+998900000009').exists())


class OrderStockTests(PanelData):
    """Paneldagi har bir o'zgarishdan keyin ombor qoldig'i buyurtmaga mos bo'lishi kerak."""

    def setUp(self):
        self.client.force_login(self.boss)

    def save(self, order=None, rows=None, **fields):
        """rows: [(mahsulot, soni)], berilmasa buyurtmadagi qatorlar o'zgarmaydi."""
        saved = list(order.items.order_by('pk')) if order else []
        if rows is None:
            rows = [(row.item, row.quantity) for row in saved]
        data = {
            'status': order.status if order else 'new', 'client': self.client_user.pk,
            'specialist': '', 'scheduled_at': '', 'address': 'Toshkent', 'comment': '',
            'items-TOTAL_FORMS': max(len(rows), len(saved)), 'items-INITIAL_FORMS': len(saved),
            **fields,
        }
        for i, row in enumerate(saved):
            data |= {
                f'items-{i}-id': row.pk, f'items-{i}-order': order.pk,
                f'items-{i}-item': row.item_id, f'items-{i}-quantity': row.quantity,
                f'items-{i}-unit_price': '1000000',
            }
            if i >= len(rows):
                data[f'items-{i}-DELETE'] = 'on'
        for i, (item, quantity) in enumerate(rows):
            data |= {
                f'items-{i}-item': item.pk, f'items-{i}-quantity': quantity,
                f'items-{i}-unit_price': '1000000',
            }
        url = (
            reverse('admin:orders_order_change', args=[order.pk])
            if order
            else reverse('admin:orders_order_add')
        )
        page = self.client.post(url, data, follow=True)
        if order:
            order.refresh_from_db()
        return page

    def assertStock(self, in_store, free=None):
        """in_store: ombordagi soni, free: yangi mijoz olishi mumkin bo'lgani."""
        phone = stock.with_held(Item.objects.filter(pk=self.phone.pk)).get()
        self.assertEqual(
            (phone.stock_quantity, stock.free(phone)), (in_store, in_store if free is None else free)
        )

    def test_stock_drops_only_when_money_arrives(self):
        order = self.make_order(quantity=2)
        self.save(order)
        self.assertStock(2)
        page = self.save(order, status='confirmed')
        self.assertContains(page, 'Band qilindi: Sinov telefon × 2')
        self.assertStock(2, free=0)
        page = self.save(order, pay='cash')
        self.assertContains(page, 'Ombordan olindi: Sinov telefon × 2')
        self.assertNotContains(page, 'Band olib tashlandi')
        self.assertStock(0)
        self.assertTrue(order.is_paid)
        self.assertEqual(order.payment_method, 'cash')
        for status in ('in_progress', 'completed', 'completed'):
            self.save(order, status=status)
            self.assertStock(0)

    def test_paying_twice_takes_stock_once(self):
        order = self.make_order(quantity=1)
        self.save(order, pay='card')
        paid_at = order.paid_at
        self.save(order, pay='cash')
        self.assertStock(1)
        self.assertEqual((order.paid_at, order.payment_method), (paid_at, 'card'))

    def test_paying_a_new_order_confirms_it(self):
        order = self.make_order(quantity=1)
        self.save(order, pay='card')
        self.assertEqual(order.status, Order.Status.CONFIRMED)

    def test_payment_can_be_undone(self):
        order = self.make_order(status=Order.Status.CONFIRMED, quantity=2)
        self.save(order, pay='cash')
        page = self.save(order, pay='undo')
        self.assertContains(page, 'Omborga qaytdi: Sinov telefon × 2')
        self.assertFalse(order.is_paid)
        self.assertEqual(order.payment_method, '')
        self.assertStock(2, free=0)

    def test_saving_the_form_keeps_the_payment(self):
        order = self.make_order(quantity=1)
        self.save(order, pay='cash')
        self.save(order, address='Samarqand')
        self.assertEqual(order.address, 'Samarqand')
        self.assertTrue(order.is_paid)
        self.assertStock(1)

    def test_last_one_is_sold_once(self):
        first, second = self.make_order(quantity=2), self.make_order(quantity=1)
        self.save(first, status='confirmed')
        for fields in ({'status': 'confirmed'}, {'pay': 'cash'}):
            page = self.save(second, **fields)
            self.assertContains(page, 'Omborda qolmagan.')
            self.assertEqual(second.status, Order.Status.NEW)
            self.assertFalse(second.is_paid)
            self.assertContains(page, "To&#x27;lanmagan")
            self.assertContains(page, 'data-pay="cash"')
        self.save(first, pay='cash')
        self.assertStock(0)
        self.save(first, status='cancelled')
        self.save(second, pay='cash')
        self.assertTrue(second.is_paid)
        self.assertStock(1)

    def test_cancelling_a_paid_order_returns_stock_once(self):
        order = self.make_order(quantity=2)
        self.save(order, pay='cash')
        page = self.save(order, status='cancelled')
        self.assertContains(page, 'Omborga qaytdi: Sinov telefon × 2')
        self.assertContains(page, 'qaytarishni unutmang')
        self.assertStock(2)
        page = self.save(order, status='cancelled')
        self.assertNotContains(page, 'Omborga qaytdi')
        self.assertNotContains(page, 'qaytarishni unutmang')
        self.assertStock(2)
        page = self.save(order, status='confirmed')
        self.assertContains(page, 'Ombordan olindi: Sinov telefon × 2')
        self.assertStock(0)

    def test_cancelling_an_unpaid_order_frees_the_products(self):
        order = self.make_order(status=Order.Status.CONFIRMED, quantity=2)
        self.assertStock(2, free=0)
        page = self.save(order, status='cancelled')
        self.assertContains(page, 'Band olib tashlandi: Sinov telefon × 2')
        self.assertStock(2)

    def test_deleting_an_unpaid_order_frees_the_products(self):
        one = self.make_order(status=Order.Status.CONFIRMED)
        self.make_order(status=Order.Status.CONFIRMED)
        self.assertStock(2, free=0)
        self.client.post(reverse('admin:orders_order_delete', args=[one.pk]), {'post': 'yes'})
        self.assertStock(2, free=1)
        self.client.post(
            reverse('admin:orders_order_changelist'),
            {
                'action': 'delete_selected', 'post': 'yes',
                '_selected_action': list(Order.objects.values_list('pk', flat=True)),
            },
        )
        self.assertFalse(Order.objects.exists())
        self.assertStock(2)

    def test_cancelled_order_cannot_be_paid(self):
        order = self.make_order(status=Order.Status.CANCELLED)
        # 'new': sahifa mijoz bekor qilishidan oldin ochilgan
        for status in ('cancelled', 'new'):
            page = self.save(order, pay='cash', status=status)
            self.assertContains(page, 'Bu buyurtma bekor qilingan')
            self.assertFalse(order.is_paid)
            self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertStock(2)

    def test_changing_the_quantity(self):
        order = self.make_order(quantity=1, paid=True)
        Item.objects.filter(pk=self.phone.pk).update(stock_quantity=2)
        page = self.save(order, rows=[(self.phone, 3)])
        self.assertContains(page, "summasi o&#x27;zgardi")
        self.assertStock(0)
        page = self.save(order, rows=[(self.phone, 4)])
        self.assertContains(page, "ko&#x27;pi bilan 3 dona")
        self.assertStock(0)
        self.save(order, rows=[(self.phone, 1)])
        self.assertStock(2)

    def test_changing_the_held_quantity(self):
        order = self.make_order(status=Order.Status.CONFIRMED, quantity=1)
        self.save(order, rows=[(self.phone, 2)])
        self.assertStock(2, free=0)
        page = self.save(order, rows=[(self.phone, 3)])
        self.assertContains(page, "ko&#x27;pi bilan 2 dona")
        self.save(order, rows=[])
        self.assertStock(2)

    def test_store_count_lowered_by_hand(self):
        order = self.make_order(status=Order.Status.CONFIRMED, quantity=2)
        Item.objects.filter(pk=self.phone.pk).update(stock_quantity=1)
        self.save(order, address='Samarqand')
        self.assertEqual(order.address, 'Samarqand')
        page = self.save(order, pay='cash')
        self.assertContains(page, "ko&#x27;pi bilan 1 dona")
        self.assertFalse(order.is_paid)
        self.assertStock(1, free=0)

    def test_order_created_in_the_panel(self):
        self.save(rows=[(self.phone, 2), (self.repair, 1)], status='confirmed')
        order = Order.objects.get()
        self.assertStock(2, free=0)
        self.save(order, pay='card')
        self.assertStock(0)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.stock_quantity, 0)
        self.save(rows=[(self.phone, 1)], status='confirmed')
        self.assertEqual(Order.objects.count(), 1)

    def test_new_and_cancelled_orders_take_nothing(self):
        for status in ('new', 'cancelled'):
            self.save(rows=[(self.phone, 50)], status=status)
        self.assertEqual(Order.objects.count(), 2)
        self.assertStock(2)

    def test_payment_is_written_to_history(self):
        order = self.make_order()
        self.save(order, pay='cash')
        page = self.client.get(reverse('admin:orders_order_history', args=[order.pk]))
        self.assertContains(page, "To&#x27;lov")


class CompileCommandTests(SimpleTestCase):
    def test_command_rebuilds_the_same_files(self):
        before = {path: path.read_bytes() for path in Path(LOCALE).glob('*.mo')}
        call_command('compile_uz', stdout=StringIO())
        self.assertEqual({path: path.read_bytes() for path in before}, before)
