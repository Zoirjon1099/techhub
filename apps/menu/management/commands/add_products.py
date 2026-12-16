"""Katalogga mahsulotlarni rasmi, narxi va ombordagi soni bilan bir marta qo'shadi.

Narx: O'zbekiston do'konlaridagi narx (2026-yil 16-dekabr) minus 5 000 so'm.
Nomi bazada bor mahsulotga tegilmaydi, shuning uchun qayta ishga tushirish xavfsiz.
"""
from decimal import Decimal
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.menu.models import Category, Item

PHOTOS = Path(__file__).resolve().parents[2] / 'catalog'
DISCOUNT = 5_000
STOCK = 10

# kategoriya, nomi, bozordagi narx, rasm fayli, tavsif qatorlari, rasm muallifi (CC0 bo'lsa bo'sh)
PRODUCTS = [
    ('Telefon', 'iPhone 17 Pro Max 256GB', 16_456_000, 'iphone-17-pro-max', [
        "6.9 dyuymli Super Retina XDR ekran, 120 Hz",
        "A19 Pro protsessori",
        "Uchta 48 MP orqa kamera, 18 MP old kamera",
        "256 GB xotira",
        "USB-C",
        "Rasmdagi rangi: to'q sariq",
    ], ''),
    ('Telefon', 'iPhone 17 Pro 256GB', 15_799_000, 'iphone-17-pro', [
        "6.3 dyuymli Super Retina XDR ekran, 120 Hz",
        "A19 Pro protsessori",
        "Uchta 48 MP orqa kamera, 18 MP old kamera",
        "256 GB xotira",
        "USB-C",
        "Rasmdagi rangi: kumush",
    ], ''),
    ('Telefon', 'iPhone 17 256GB', 11_974_000, 'iphone-17', [
        "6.3 dyuymli Super Retina XDR ekran, 120 Hz",
        "A19 protsessori",
        "Ikkita 48 MP orqa kamera, 18 MP old kamera",
        "256 GB xotira",
        "USB-C",
        "Rasmdagi rangi: lavanda",
    ], ''),
    ('Telefon', 'iPhone Air 256GB', 12_099_000, 'iphone-air', [
        "Juda yupqa korpus: 5.6 mm",
        "6.5 dyuymli Super Retina XDR ekran, 120 Hz",
        "A19 Pro protsessori",
        "48 MP orqa kamera, 18 MP old kamera",
        "256 GB xotira",
        "Faqat eSIM bilan ishlaydi, oddiy SIM karta qo'yilmaydi",
        "Rasmdagi rangi: qora",
    ], ''),
    ('Telefon', 'Samsung Galaxy S26 Ultra 12/256GB', 13_499_000, 'galaxy-s26-ultra', [
        "Snapdragon 8 Elite Gen 5 protsessori",
        "12 GB operativ xotira, 256 GB xotira",
        "5000 mAh batareya, 60 W tez quvvatlash",
        "S Pen qalami bilan",
        "Og'irligi 214 g",
        "Rasmdagi rangi: binafsha",
    ], 'Kyu3a, CC BY-SA 4.0'),
    ('Telefon', 'Samsung Galaxy S26 12/256GB', 10_580_000, 'galaxy-s26', [
        "12 GB operativ xotira, 256 GB xotira",
        "4300 mAh batareya, 25 W quvvatlash",
        "Ixcham va yengil: 167 g",
        "Rasmdagi rangi: oq",
    ], '茅野ふたば, CC BY-SA 4.0'),
    ('Telefon', 'Samsung Galaxy A57 5G 8/128GB', 4_899_000, 'galaxy-a57', [
        "6.7 dyuymli Super AMOLED+ ekran, 120 Hz",
        "Exynos 1680 protsessori",
        "50 MP asosiy kamera, optik stabilizatsiya",
        "8 GB operativ xotira, 128 GB xotira",
        "5000 mAh batareya, 45 W tez quvvatlash",
        "Rasmdagi rangi: to'q ko'k",
    ], '茅野ふたば, CC BY-SA 4.0'),
    ('Telefon', 'Samsung Galaxy A37 5G 8/128GB', 4_459_000, 'galaxy-a37', [
        "6.7 dyuymli Super AMOLED ekran, 120 Hz",
        "Exynos 1480 protsessori",
        "50 MP asosiy kamera, optik stabilizatsiya",
        "8 GB operativ xotira, 128 GB xotira",
        "5000 mAh batareya, 45 W tez quvvatlash",
        "Rasmdagi rangi: och binafsha",
    ], 'Maksdroider, CC BY 4.0'),
    ('Telefon', 'Xiaomi Redmi Note 17 4/128GB', 2_498_000, 'redmi-note-17', [
        "4 GB operativ xotira, 128 GB xotira",
        "Ikkita orqa kamera",
        "Rasmdagi rangi: binafsha",
    ], '茅野ふたば, CC BY-SA 4.0'),
    ('Quloqchin', 'Apple AirPods Pro 3', 2_999_000, 'airpods-pro-3', [
        "Faol shovqin pasaytirish va shaffof rejim",
        "Yurak urishini o'lchash",
        "H2 protsessori",
        "Quloqqa zich o'tiradigan yumshoq uchliklar",
        "USB-C quvvatlash g'ilofi",
    ], 'Burkhard Mücke, CC BY-SA 4.0'),
    ('Quloqchin', 'Apple AirPods 5', 1_889_000, 'airpods-5', [
        "2026-yilgi yangi model",
        "Faol shovqin pasaytirish",
        "Chang va suvdan himoya: IP57",
        "USB-C quvvatlash g'ilofi",
    ], 'Cheeseburgahhh, CC BY-SA 4.0'),
    ('Quloqchin', 'Apple AirPods 4', 1_785_000, 'airpods-4', [
        "Standart versiya, faol shovqin pasaytirishsiz",
        "H2 protsessori, Bluetooth 5.3",
        "Chang va suvdan himoya: IP54",
        "USB-C quvvatlash g'ilofi",
    ], ''),
    ('Soat', 'Apple Watch SE 2 40mm', 3_158_000, 'apple-watch-se-2', [
        "40 mm korpus, GPS",
        "S8 protsessori",
        "Yurak urishi, uyqu va mashqlarni kuzatish",
        "50 metrgacha suvga chidamli",
        "Faqat iPhone bilan ishlaydi",
        "Rasmdagi rangi: qora (Midnight). Tasmasi rasmdagidan farq qilishi mumkin",
    ], ''),
    ('Ipad', 'Apple iPad Air 11 (M3) 128GB Wi-Fi', 9_006_000, 'ipad-air-11', [
        "11 dyuymli Liquid Retina ekran",
        "Apple M3 protsessori",
        "128 GB xotira",
        "12 MP orqa va old kamera",
        "Wi-Fi versiya, SIM karta qo'yilmaydi",
        "Apple Pencil Pro qo'llab-quvvatlanadi (alohida sotiladi)",
    ], '茅野ふたば, CC BY-SA 4.0'),
    ('Ipad', 'Apple iPad mini (A17 Pro) 128GB Wi-Fi', 8_210_000, 'ipad-mini-7', [
        "8.3 dyuymli Liquid Retina ekran",
        "A17 Pro protsessori",
        "128 GB xotira",
        "12 MP orqa va old kamera",
        "Wi-Fi versiya, SIM karta qo'yilmaydi",
        "Apple Pencil Pro qo'llab-quvvatlanadi (alohida sotiladi)",
    ], '茅野ふたば, CC BY-SA 4.0'),
]


class Command(BaseCommand):
    help = "Katalogga yangi mahsulotlarni rasmi, narxi va soni bilan qo'shadi (borlariga tegmaydi)."

    @transaction.atomic
    def handle(self, *args, **options):
        added = 0
        # Sayt yangi qo'shilganini birinchi ko'rsatadi, shuning uchun teskari tartibda qo'shamiz
        for category_name, name, market_price, photo, lines, credit in reversed(PRODUCTS):
            if Item.objects.filter(name__iexact=name).exists():
                self.stdout.write(f"  bor, tegilmadi: {name}")
                continue
            category = Category.objects.filter(name__iexact=category_name).first()
            if category is None:
                category = Category.objects.create(name=category_name)
            description = [f'- {line}' for line in lines]
            if credit:
                description.append(f"Rasm: {credit}, Wikimedia Commons (foni almashtirilgan)")
            item = Item(
                category=category,
                item_type=Item.ItemType.PRODUCT,
                name=name,
                description='\n'.join(description),
                price=Decimal(market_price - DISCOUNT),
                stock_quantity=STOCK,
                is_available=True,
            )
            item.image.save(f'{photo}.jpg', ContentFile((PHOTOS / f'{photo}.jpg').read_bytes()), save=False)
            item.full_clean()
            item.save()
            added += 1
            self.stdout.write(f"  qo'shildi: {name}, {item.price} so'm, {STOCK} dona")
        self.stdout.write(self.style.SUCCESS(f"Yangi mahsulotlar: {added} ta"))
