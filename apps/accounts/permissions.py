from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import User


class IsAdmin(BasePermission):
    """Faqat Admin roli (yoki Django superuser) uchun ruxsat beradi."""

    message = "Bu amal faqat tizim administratori (Admin) uchun ruxsat etilgan."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == User.Role.ADMIN or request.user.is_superuser)
        )


class IsManager(BasePermission):
    """Faqat Menejer roli uchun ruxsat beradi."""

    message = "Bu amal faqat Menejer uchun ruxsat etilgan."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.MANAGER
        )


class IsAdminOrManager(BasePermission):
    """Admin yoki Menejer (xodimlar) uchun ruxsat beradi."""

    message = "Bu amal faqat Admin yoki Menejer uchun ruxsat etilgan."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or request.user.role in (User.Role.ADMIN, User.Role.MANAGER)
            )
        )


class IsAdminOrManagerOrReadOnly(BasePermission):
    """Katalog uchun: hamma o'qiy oladi (GET), lekin faqat Admin/Menejer o'zgartira oladi."""

    message = "Katalogni o'zgartirish faqat Admin yoki Menejer uchun ruxsat etilgan."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or request.user.role in (User.Role.ADMIN, User.Role.MANAGER)
            )
        )


class IsAssignedSpecialist(BasePermission):
    """Faqat buyurtmaga biriktirilgan aniq Usta (specialist) uchun ruxsat beradi."""

    message = "Siz faqat o'zingizga biriktirilgan buyurtmalar bilan ishlay olasiz."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.SPECIALIST
        )

    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.SPECIALIST
            and getattr(obj, 'specialist_id', None) == request.user.id
        )


class IsOwnerOrStaff(BasePermission):
    """Obyekt egasi (buyurtma mijozi) yoki boshqaruv xodimlari (Admin/Menejer) uchun ruxsat."""

    message = "Siz faqat o'zingizga tegishli ma'lumotlarga kira olasiz."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser or request.user.role in (
            User.Role.ADMIN,
            User.Role.MANAGER,
        ):
            return True

        return getattr(obj, 'client_id', None) == request.user.id
