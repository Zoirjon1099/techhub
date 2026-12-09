from decouple import config
from django.core.management.base import BaseCommand

from apps.accounts.models import User


class Command(BaseCommand):
    help = "ADMIN_PHONE / ADMIN_PASSWORD / ADMIN_NAME muhit o'zgaruvchilaridan superuser yaratadi (mavjud bo'lsa tegmaydi)."

    def handle(self, *args, **options):
        phone = config('ADMIN_PHONE', default='')
        password = config('ADMIN_PASSWORD', default='')
        name = config('ADMIN_NAME', default='Asosiy Admin')
        if not phone or not password:
            self.stdout.write('ADMIN_PHONE/ADMIN_PASSWORD berilmagan — o\'tkazib yuborildi.')
            return
        if User.objects.filter(phone_number=phone).exists():
            self.stdout.write('Admin allaqachon mavjud.')
            return
        User.objects.create_superuser(phone_number=phone, password=password, full_name=name)
        self.stdout.write(self.style.SUCCESS(f'Superuser yaratildi: {phone}'))
