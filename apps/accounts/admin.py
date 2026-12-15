from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm, BaseUserCreationForm
from django.utils.html import format_html

from apps.backoffice.admin import TabsFilter, TechHubModelAdmin
from apps.backoffice.formats import phone_link, when

from .models import User


class TechHubUserCreationForm(BaseUserCreationForm):
    """`username` yo'q Custom User uchun yaratish formasi (telefon raqami asosida)."""

    class Meta:
        model = User
        fields = ('phone_number', 'full_name', 'role')


@admin.register(User)
class UserAdmin(TechHubModelAdmin, BaseUserAdmin):
    add_form = TechHubUserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = ('person', 'phone', 'role_badge', 'is_active', 'joined')
    list_display_links = ('person',)
    list_filter = (('role', TabsFilter), 'is_active', 'date_joined')
    search_fields = ('phone_number', 'full_name')
    search_hint = 'Ismi yoki telefoni'
    ordering = ('-date_joined',)
    readonly_fields = ('date_joined', 'last_login')

    fieldsets = (
        ("Shaxsiy ma'lumotlar", {'fields': ('full_name', 'phone_number', 'password')}),
        (
            'Rol va holat',
            {'classes': ('side',), 'fields': ('avatar', 'role', 'is_active', 'last_login', 'date_joined')},
        ),
        (
            "Qo'shimcha ruxsatlar",
            {
                'classes': ('collapse',),
                'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions'),
            },
        ),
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

    @admin.display(description='Ismi', ordering='full_name')
    def person(self, obj):
        name = obj.full_name or 'Ismi kiritilmagan'
        if obj.avatar:
            return format_html(
                '<span class="who"><img class="who__pic" src="{}" alt="">{}</span>', obj.avatar.url, name
            )
        return format_html(
            '<span class="who"><span class="who__pic" aria-hidden="true">{}</span>{}</span>',
            (obj.full_name or '?')[0].upper(),
            name,
        )

    @admin.display(description='Telefon raqami', ordering='phone_number')
    def phone(self, obj):
        return phone_link(obj.phone_number)

    @admin.display(description="Ro'yxatdan o'tgan", ordering='date_joined')
    def joined(self, obj):
        return when(obj.date_joined)

    @admin.display(description='Rol', ordering='role')
    def role_badge(self, obj):
        return format_html('<span class="role role--{}">{}</span>', obj.role, obj.get_role_display())
