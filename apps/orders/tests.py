import shutil
import tempfile
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.menu.models import Category, Item
from apps.orders.models import Order, OrderItem

User = get_user_model()

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='techhub_test_media_')


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class TechHubBusinessAndSecurityTests(APITestCase):
    """TechHub loyihasining asosiy biznes-mantiq va xavfsizlik avtotestlari."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        cache.clear()

        self.admin_user = User.objects.create_superuser(
            phone_number='+998901110001',
            full_name='Test Admin',
            password='StrongPassword123!',
        )
        self.manager_user = User.objects.create_user(
            phone_number='+998901110002',
            full_name='Test Menejer',
            password='StrongPassword123!',
            role=User.Role.MANAGER,
        )
        self.specialist_user = User.objects.create_user(
            phone_number='+998901110003',
            full_name='Test Usta',
            password='StrongPassword123!',
            role=User.Role.SPECIALIST,
        )
        self.client_a = User.objects.create_user(
            phone_number='+998901110004',
            full_name='Mijoz A',
            password='StrongPassword123!',
            role=User.Role.CLIENT,
        )
        self.client_b = User.objects.create_user(
            phone_number='+998901110005',
            full_name='Mijoz B',
            password='StrongPassword123!',
            role=User.Role.CLIENT,
        )

        self.category = Category.objects.create(name='Smartfonlar', is_active=True)
        self.product = Item.objects.create(
            category=self.category,
            item_type=Item.ItemType.PRODUCT,
            name='iPhone 16 Pro',
            description='Test smartfon',
            price=Decimal('15000000.00'),
            stock_quantity=5,
            is_available=True,
        )
        self.service = Item.objects.create(
            category=self.category,
            item_type=Item.ItemType.SERVICE,
            name='Ekran almashtirish',
            description='Test xizmat',
            price=Decimal('1500000.00'),
            stock_quantity=0,
            is_available=True,
        )

    def _create_valid_image(self, name='test.png'):
        buffer = BytesIO()
        img = Image.new('RGB', (50, 50), color='blue')
        img.save(buffer, format='PNG')
        buffer.seek(0)
        return SimpleUploadedFile(name, buffer.read(), content_type='image/png')

    # 1-TEST: Ro'yxatdan o'tishda Role Escalation himoyasi
    def test_01_register_ignores_admin_role_attempt(self):
        url = reverse('auth-register')
        payload = {
            'phone_number': '+998907776655',
            'full_name': 'Xaker Urinishi',
            'password': 'SafePassword2026!',
            'password_confirm': 'SafePassword2026!',
            'role': 'admin',
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user']['role'], User.Role.CLIENT)
        self.assertFalse(response.data['user']['is_staff'])
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    # 2-TEST: Logout qilingan refresh token blacklist ga tushishi
    def test_02_logout_blacklists_refresh_token(self):
        login_res = self.client.post(
            reverse('auth-login'),
            {'phone_number': self.client_a.phone_number, 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        access_token = login_res.data['access']
        refresh_token = login_res.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_res = self.client.post(
            reverse('auth-logout'),
            {'refresh': refresh_token},
            format='json',
        )
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        refresh_res = self.client.post(
            reverse('auth-token-refresh'),
            {'refresh': refresh_token},
            format='json',
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_401_UNAUTHORIZED)

    # 3-TEST: Katalog RBAC
    def test_03_menu_rbac_permissions(self):
        url = reverse('item-list')
        payload = {
            'category': self.category.id,
            'item_type': Item.ItemType.PRODUCT,
            'name': 'AirPods 4',
            'price': '2500000.00',
            'stock_quantity': 10,
        }

        self.client.force_authenticate(user=self.client_a)
        res_client = self.client.post(url, payload, format='json')
        self.assertEqual(res_client.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.manager_user)
        res_manager = self.client.post(url, payload, format='json')
        self.assertEqual(res_manager.status_code, status.HTTP_201_CREATED)

    # 4-TEST: Narx soxtalashtirishga qarshi himoya; to'lanmagan buyurtma omborni kamaytirmasligi
    def test_04_order_calculates_price_on_server_and_leaves_stock(self):
        self.client.force_authenticate(user=self.client_a)
        url = reverse('order-list')
        payload = {
            'address': 'Toshkent sh., Yunusobod 5-kvartal',
            'total_price': '1.00',
            'items': [
                {'item': self.product.id, 'quantity': 2},
                {'item': self.service.id, 'quantity': 1},
            ],
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(response.data['total_price']), Decimal('31500000.00'))

        self.assertIsNone(response.data['paid_at'])
        self.assertStock(5)

    # 5-TEST: Omborda qoldiq yetmaganda buyurtma rad etilishi
    def test_05_order_fails_when_stock_is_insufficient(self):
        self.client.force_authenticate(user=self.client_a)
        url = reverse('order-list')
        payload = {
            'address': 'Toshkent sh., Chilonzor',
            'items': [
                {'item': self.product.id, 'quantity': 99},
            ],
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

    # 6-TEST: IDOR himoyasi (Buyurtma va PDF kvitansiya)
    def test_06_idor_protection_on_order_and_pdf_receipt(self):
        order = Order.objects.create(
            client=self.client_a,
            address='Toshkent sh., Shayxontohur',
            total_price=self.service.price,
        )
        OrderItem.objects.create(
            order=order,
            item=self.service,
            quantity=1,
            unit_price=self.service.price,
        )

        self.client.force_authenticate(user=self.client_b)
        detail_res = self.client.get(reverse('order-detail', kwargs={'pk': order.id}))
        receipt_res_b = self.client.get(reverse('order-receipt', kwargs={'pk': order.id}))
        self.assertEqual(detail_res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(receipt_res_b.status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(user=self.client_a)
        receipt_res_a = self.client.get(reverse('order-receipt', kwargs={'pk': order.id}))
        self.assertEqual(receipt_res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(receipt_res_a['Content-Type'], 'application/pdf')
        pdf_bytes = b''.join(receipt_res_a.streaming_content)
        self.assertTrue(pdf_bytes.startswith(b'%PDF-'))

    # 7-TEST: Usta faqat o'z buyurtmasining statusini o'zgartira olishi
    def test_07_specialist_can_only_update_allowed_status(self):
        order = Order.objects.create(
            client=self.client_a,
            specialist=self.specialist_user,
            status=Order.Status.CONFIRMED,
            address='Toshkent sh., Sergeli',
            total_price=self.service.price,
        )

        self.client.force_authenticate(user=self.specialist_user)
        url = reverse('order-detail', kwargs={'pk': order.id})

        bad_res = self.client.patch(url, {'address': 'Boshqa manzil'}, format='json')
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        good_res = self.client.patch(url, {'status': Order.Status.IN_PROGRESS}, format='json')
        self.assertEqual(good_res.status_code, status.HTTP_200_OK)
        self.assertEqual(good_res.data['status'], Order.Status.IN_PROGRESS)

    # 8-TEST: Soxta rasm va 2MB dan katta fayl rad etilishi
    def test_08_image_validation_rejects_fake_and_oversized_files(self):
        self.client.force_authenticate(user=self.manager_user)
        url = reverse('item-list')

        fake_image = SimpleUploadedFile(
            'virus.jpg',
            b'this is not a real image content',
            content_type='image/jpeg',
        )
        res_fake = self.client.post(
            url,
            {
                'category': self.category.id,
                'item_type': Item.ItemType.PRODUCT,
                'name': 'Soxta Rasmli Tovar',
                'price': '100000.00',
                'stock_quantity': 2,
                'image': fake_image,
            },
            format='multipart',
        )
        self.assertEqual(res_fake.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('image', res_fake.data)

        # 2MB dan katta (haqiqiy PNG sarlavhasi + to'ldirma) fayl
        oversized = SimpleUploadedFile(
            'big.png',
            self._create_valid_image().read() + b'0' * (2 * 1024 * 1024 + 10),
            content_type='image/png',
        )
        res_big = self.client.post(
            url,
            {
                'category': self.category.id,
                'item_type': Item.ItemType.PRODUCT,
                'name': 'Katta Rasmli Tovar',
                'price': '100000.00',
                'stock_quantity': 2,
                'image': oversized,
            },
            format='multipart',
        )
        self.assertEqual(res_big.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('image', res_big.data)

        valid_image = self._create_valid_image('real_gadget.png')
        res_valid = self.client.post(
            url,
            {
                'category': self.category.id,
                'item_type': Item.ItemType.PRODUCT,
                'name': 'Haqiqiy Rasmli Tovar',
                'price': '100000.00',
                'stock_quantity': 2,
                'image': valid_image,
            },
            format='multipart',
        )
        self.assertEqual(res_valid.status_code, status.HTTP_201_CREATED)

    def _order_by_client(self, quantity=2):
        self.client.force_authenticate(user=self.client_a)
        response = self.client.post(
            reverse('order-list'),
            {
                'address': 'Toshkent sh., Mirobod',
                'items': [
                    {'item': self.product.id, 'quantity': quantity},
                    {'item': self.service.id, 'quantity': 1},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return Order.objects.get(pk=response.data['id'])

    def _set_status(self, order, new_status):
        self.client.force_authenticate(user=self.manager_user)
        return self.client.patch(
            reverse('order-detail', kwargs={'pk': order.id}), {'status': new_status}, format='json'
        )

    def _pay(self, order):
        Order.objects.filter(pk=order.pk).update(paid_at=timezone.now(), payment_method='cash')

    def assertStock(self, in_store, free=None):
        """in_store: ombordagi soni, free: saytda mijozga ko'rinadigan bo'sh soni."""
        data = self.client.get(reverse('item-detail', kwargs={'pk': self.product.id})).data
        self.assertEqual(
            (data['stock_quantity'], data['available_quantity']),
            (in_store, in_store if free is None else free),
        )
        self.service.refresh_from_db()
        self.assertEqual(self.service.stock_quantity, 0)

    # 9-TEST: To'lanmagan buyurtma omborni kamaytirmaydi, tasdiqlangani esa mahsulotni band qiladi
    def test_09_confirming_holds_and_cancelling_frees(self):
        order = self._order_by_client(quantity=2)
        self.assertStock(5)
        for new_status, free in (
            ('confirmed', 3), ('in_progress', 3), ('cancelled', 5), ('cancelled', 5),
            ('new', 5), ('completed', 3), ('cancelled', 5),
        ):
            response = self._set_status(order, new_status)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertStock(5, free=free)

    # 10-TEST: Bo'sh mahsulot yetmasa, buyurtma tasdiqlanmasligi
    def test_10_cannot_confirm_order_without_stock(self):
        order = self._order_by_client(quantity=4)
        other = self._order_by_client(quantity=2)
        self._set_status(other, 'confirmed')
        response = self._set_status(order, 'confirmed')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Mavjud: 3 dona, kerak: 4 dona', str(response.data['detail']))
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.NEW)
        self.assertStock(5, free=3)

    # 11-TEST: Band qilingan mahsulotga boshqa mijoz buyurtma bera olmasligi
    def test_11_held_products_cannot_be_ordered(self):
        self._set_status(self._order_by_client(quantity=4), 'confirmed')
        self.client.force_authenticate(user=self.client_b)
        payload = {'address': 'Toshkent', 'items': [{'item': self.product.id, 'quantity': 2}]}
        response = self.client.post(reverse('order-list'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Mavjud: 1 dona', str(response.data))

    # 12-TEST: Mijoz faqat yangi va to'lanmagan buyurtmasini bekor qila olishi
    def test_12_client_cannot_cancel_a_paid_order(self):
        order = self._order_by_client(quantity=2)
        url = reverse('order-cancel', kwargs={'pk': order.id})
        self._pay(order)
        self.assertEqual(self.client.post(url).status_code, status.HTTP_400_BAD_REQUEST)
        Order.objects.filter(pk=order.pk).update(paid_at=None)
        self.assertEqual(self.client.post(url).status_code, status.HTTP_200_OK)
        self.assertStock(5)
        self.assertEqual(self.client.post(url).status_code, status.HTTP_400_BAD_REQUEST)

    # 13-TEST: To'lov holatini mijoz o'zi yoki kabinet orqali hech kim o'zgartira olmasligi
    def test_13_payment_cannot_be_set_through_the_api(self):
        paid = {'paid_at': '2026-12-16T10:00:00Z', 'payment_method': 'cash', 'pay': 'cash'}
        self.client.force_authenticate(user=self.client_a)
        payload = {
            'address': 'Toshkent', 'items': [{'item': self.product.id, 'quantity': 1}], **paid,
        }
        response = self.client.post(reverse('order-list'), payload, format='json')
        self.assertIsNone(response.data['paid_at'])
        self.client.force_authenticate(user=self.manager_user)
        url = reverse('order-detail', kwargs={'pk': response.data['id']})
        response = self.client.patch(url, {'status': 'confirmed', **paid}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data['paid_at'])

    # 14-TEST: Kabinetda holat o'zgarsa, to'lov saqlanib qolishi; bekor qilinsa, mahsulot qaytishi
    def test_14_paid_order_in_the_cabinet(self):
        order = self._order_by_client(quantity=2)
        self._pay(order)
        Item.objects.filter(pk=self.product.pk).update(stock_quantity=3)
        for new_status, in_store in (
            ('confirmed', 3), ('completed', 3), ('cancelled', 5), ('cancelled', 5), ('confirmed', 3),
        ):
            response = self._set_status(order, new_status)
            self.assertIsNotNone(response.data['paid_at'])
            self.assertEqual(response.data['payment_method_display'], 'Naqd')
            self.assertStock(in_store)


class PaymentMigrationTests(TransactionTestCase):
    """0002: eski qoidada ombordan olingan, lekin to'lanmagan mahsulotlar qaytishi kerak."""

    def migrate(self, name):
        executor = MigrationExecutor(connection)
        executor.migrate([('orders', name)])
        return executor.loader.project_state([('orders', name)]).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_unpaid_orders_give_products_back(self):
        apps = self.migrate('0001_initial')
        Category_, Item_ = apps.get_model('menu', 'Category'), apps.get_model('menu', 'Item')
        Order_, Row = apps.get_model('orders', 'Order'), apps.get_model('orders', 'OrderItem')
        client = apps.get_model('accounts', 'User').objects.create(phone_number='+998901112233')
        category = Category_.objects.create(name='Telefon', slug='telefon')
        phone = Item_.objects.create(category=category, name='A', price=1, stock_quantity=0)
        repair = Item_.objects.create(category=category, name='B', price=1, item_type='service')
        for quantity, state in enumerate(
            ('new', 'confirmed', 'in_progress', 'completed', 'cancelled'), start=1
        ):
            order = Order_.objects.create(client=client, status=state, address='x')
            Row.objects.create(order=order, item=phone, quantity=quantity, unit_price=1)
            Row.objects.create(order=order, item=repair, quantity=1, unit_price=1)

        self.migrate('0002_order_payment')
        self.assertEqual(Item.objects.get(pk=phone.pk).stock_quantity, 1 + 2 + 3)
        self.assertEqual(Item.objects.get(pk=repair.pk).stock_quantity, 0)
        paid = Order.objects.filter(paid_at__isnull=False)
        self.assertEqual([order.status for order in paid], ['completed'])
        self.assertEqual(paid[0].paid_at, paid[0].updated_at)
