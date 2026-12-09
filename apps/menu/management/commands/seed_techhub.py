from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.menu.models import Category, Item
from apps.orders.models import Order, OrderItem

User = get_user_model()


class Command(BaseCommand):
    help = "TechHub loyihasi uchun realistik test foydalanuvchilar, katalog va buyurtmalarni yaratadi."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("TechHub test ma'lumotlari yaratilmoqda..."))

        users_data = [
            {
                'phone_number': '+998901000001',
                'full_name': 'Sardor Adminov',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'phone_number': '+998901000002',
                'full_name': 'Madina Menejereva',
                'role': User.Role.MANAGER,
                'is_staff': True,
                'is_superuser': False,
            },
            {
                'phone_number': '+998901000003',
                'full_name': 'Jasur Usta (Apple/Samsung)',
                'role': User.Role.SPECIALIST,
                'is_staff': False,
                'is_superuser': False,
            },
            {
                'phone_number': '+998901000004',
                'full_name': 'Dilshod Mijozov',
                'role': User.Role.CLIENT,
                'is_staff': False,
                'is_superuser': False,
            },
        ]

        created_users = {}
        for data in users_data:
            user, created = User.objects.get_or_create(
                phone_number=data['phone_number'],
                defaults={
                    'full_name': data['full_name'],
                    'role': data['role'],
                    'is_staff': data['is_staff'],
                    'is_superuser': data['is_superuser'],
                },
            )
            if created:
                user.set_password('TechHub123!')
                user.save()
                self.stdout.write(f"  + Foydalanuvchi yaratildi: {user.phone_number} ({user.role})")
            created_users[data['role']] = user

        categories_names = [
            'Smartfonlar',
            'Noutbuklar',
            'Aksessuarlar',
            "Ta'mirlash xizmatlari",
        ]
        categories = {}
        for name in categories_names:
            cat, _ = Category.objects.get_or_create(name=name, defaults={'is_active': True})
            categories[name] = cat

        items_data = [
            {
                'category': categories['Smartfonlar'],
                'item_type': Item.ItemType.PRODUCT,
                'name': 'iPhone 16 Pro 256GB Natural Titanium',
                'description': 'Rasmiy kafolat, A18 Pro chipi, 120Hz ProMotion ekran, 256GB xotira.',
                'price': Decimal('15400000.00'),
                'stock_quantity': 8,
            },
            {
                'category': categories['Smartfonlar'],
                'item_type': Item.ItemType.PRODUCT,
                'name': 'Samsung Galaxy S25 Ultra 512GB',
                'description': '200MP kamera, S-Pen stilus, Snapdragon protsessor va 1 yil servis kafolati.',
                'price': Decimal('14800000.00'),
                'stock_quantity': 5,
            },
            {
                'category': categories['Noutbuklar'],
                'item_type': Item.ItemType.PRODUCT,
                'name': 'MacBook Air M3 13" 16GB/512GB',
                'description': 'Dasturchilar va dizaynerlar uchun yengil, 18 soat quvvat saqlaydigan noutbuk.',
                'price': Decimal('16900000.00'),
                'stock_quantity': 4,
            },
            {
                'category': categories['Aksessuarlar'],
                'item_type': Item.ItemType.PRODUCT,
                'name': 'AirPods Pro 2 (USB-C)',
                'description': 'Faol shovqin bostirish (ANC) va MagSafe quvvatlash qutisi bilan.',
                'price': Decimal('3100000.00'),
                'stock_quantity': 15,
            },
            {
                'category': categories["Ta'mirlash xizmatlari"],
                'item_type': Item.ItemType.SERVICE,
                'name': 'iPhone ekranini originalga almashtirish',
                'description': "True Tone saqlangan holda 1 soat ichida professional ekran almashtirish va 6 oy kafolat.",
                'price': Decimal('1850000.00'),
                'stock_quantity': 0,
            },
            {
                'category': categories["Ta'mirlash xizmatlari"],
                'item_type': Item.ItemType.SERVICE,
                'name': 'Noutbukni changdan tozalash va termopasta almashtirish',
                'description': "Arctic MX-6 termopastasi bilan sovutish tizimini to'liq profilaktika qilish.",
                'price': Decimal('350000.00'),
                'stock_quantity': 0,
            },
        ]

        created_items = {}
        for item_info in items_data:
            item, created = Item.objects.get_or_create(
                name=item_info['name'],
                defaults=item_info,
            )
            if created:
                self.stdout.write(f"  + Katalog elementi qo'shildi: {item.name}")
            created_items[item.name] = item

        if not Order.objects.exists():
            client = created_users[User.Role.CLIENT]
            specialist = created_users[User.Role.SPECIALIST]

            repair_order = Order.objects.create(
                client=client,
                specialist=specialist,
                status=Order.Status.CONFIRMED,
                scheduled_at=timezone.now() + timedelta(days=1),
                address="Toshkent sh., Chilonzor tumani, 7-kvartal, 12-uy",
                comment="iPhone ekrani tushib sinib ketdi, sensor ishlayapti.",
            )
            screen_service = created_items['iPhone ekranini originalga almashtirish']
            OrderItem.objects.create(
                order=repair_order,
                item=screen_service,
                quantity=1,
                unit_price=screen_service.price,
            )
            repair_order.recalculate_total(save=True)

            shop_order = Order.objects.create(
                client=client,
                status=Order.Status.NEW,
                address="Toshkent sh., Yunusobod tumani, 4-kvartal, 25-uy",
                comment="Kuryer kelishidan 30 daqiqa oldin qo'ng'iroq qilsin.",
            )
            airpods = created_items['AirPods Pro 2 (USB-C)']
            OrderItem.objects.create(
                order=shop_order,
                item=airpods,
                quantity=2,
                unit_price=airpods.price,
            )
            shop_order.recalculate_total(save=True)
            self.stdout.write("  + 2 ta namuna buyurtma yaratildi.")

        self.stdout.write(
            self.style.SUCCESS(
                "\nBarcha test ma'lumotlari tayyor! Barcha test akkauntlar paroli: TechHub123!"
            )
        )
