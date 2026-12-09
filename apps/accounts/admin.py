from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm, BaseUserCreationForm
from django.utils.html import format_html

from .models import User

admin.site.site_header = 'TechHub — Boshqaruv Paneli (SSR)'
admin.site.site_title = 'TechHub Admin'
admin.site.index_title = "Do'kon va Ta'mirlash Servisi Nazorati"


class TechHubUserCreationForm(BaseUserCreationForm):
    """`username` yo'q Custom User uchun yaratish formasi (telefon raqami asosida)."""

    class Meta:
        model = User
        fields = ('phone_number', 'full_name', 'role')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = TechHubUserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = (
        'id',
        'avatar_preview',
        'phone_number',
        'full_name',
        'role',
        'is_active',
        'is_staff',
        'date_joined',
    )
    list_display_links = ('id', 'phone_number', 'full_name')
    list_filter = ('role', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('phone_number', 'full_name')
    ordering = ('-date_joined',)
    readonly_fields = ('date_joined', 'last_login', 'avatar_preview')

    fieldsets = (
        ("Kirish ma'lumotlari", {'fields': ('phone_number', 'password')}),
        ("Shaxsiy ma'lumotlar", {'fields': ('full_name', 'role', 'avatar', 'avatar_preview')}),
        (
            'Ruxsatlar va Holat',
            {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')},
        ),
        ('Muhim sanalar', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (
            'Yangi foydalanuvchi yaratish',
            {
                'classes': ('wide',),
                'fields': (
                    'phone_number',
                    'full_name',
                    'role',
                    'password1',
                    'password2',
                ),
            },
        ),
    )

    @admin.display(description='Avatar')
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" style="width:36px;height:36px;border-radius:50%;object-fit:cover;" />',
                obj.avatar.url,
            )
        return '—'
