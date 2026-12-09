from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


phone_regex_validator = RegexValidator(
    regex=r'^\+998\d{9}$',
    message="Telefon raqami '+998901234567' formatida bo'lishi kerak.",
)


class UserManager(BaseUserManager):
    """Telefon raqami orqali oddiy foydalanuvchi va superuser yaratuvchi menejer."""

    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError('Telefon raqami kiritilishi shart.')

        phone_number = phone_number.strip()
        extra_fields.setdefault('role', User.Role.CLIENT)
        extra_fields.setdefault('is_active', True)

        user = self.model(phone_number=phone_number, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault('role', User.Role.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError("Superuser uchun is_staff=True bo'lishi shart.")
        if extra_fields.get('is_superuser') is not True:
            raise ValueError("Superuser uchun is_superuser=True bo'lishi shart.")

        return self.create_user(phone_number=phone_number, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """TechHub tizimining yagona foydalanuvchi modeli."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        MANAGER = 'manager', 'Menejer'
        SPECIALIST = 'specialist', 'Usta (Mutaxassis)'
        CLIENT = 'client', 'Mijoz'

    phone_number = models.CharField(
        max_length=13,
        unique=True,
        validators=[phone_regex_validator],
        verbose_name='Telefon raqami',
        help_text="Namuna: +998901234567",
    )
    full_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="To'liq ism-familiya",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
        verbose_name='Rol',
        db_index=True,
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='Profil rasmi',
    )
    is_active = models.BooleanField(default=True, verbose_name='Faol')
    is_staff = models.BooleanField(
        default=False,
        verbose_name='Admin paneliga kirish huquqi',
    )
    date_joined = models.DateTimeField(
        default=timezone.now,
        verbose_name="Ro'yxatdan o'tgan sana",
    )

    objects = UserManager()

    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'
        ordering = ['-date_joined']

    def __str__(self):
        display_name = self.full_name or self.phone_number
        return f'{display_name} ({self.get_role_display()})'

    def save(self, *args, **kwargs):
        # Admin va Menejer rollari Django Admin (SSR) paneliga kira olishi uchun
        if self.role in (self.Role.ADMIN, self.Role.MANAGER) or self.is_superuser:
            self.is_staff = True
        super().save(*args, **kwargs)
