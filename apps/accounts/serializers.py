from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .validators import validate_image_file


class UserSerializer(serializers.ModelSerializer):
    """Foydalanuvchi profilini o'qish uchun xavfsiz serializer (parolsiz)."""

    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'phone_number',
            'full_name',
            'role',
            'role_display',
            'avatar',
            'is_staff',
            'date_joined',
        )
        read_only_fields = fields


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Foydalanuvchi faqat o'z ismi va profil rasmini yangilashi uchun serializer."""

    class Meta:
        model = User
        fields = ('full_name', 'avatar')

    def validate_avatar(self, value):
        return validate_image_file(value)


class RegisterSerializer(serializers.ModelSerializer):
    """Yangi mijozni telefon raqami va parol bilan ro'yxatdan o'tkazish serializeri."""

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={'input_type': 'password'},
    )
    password_confirm = serializers.CharField(
        write_only=True,
        min_length=8,
        style={'input_type': 'password'},
    )

    class Meta:
        model = User
        fields = (
            'phone_number',
            'full_name',
            'password',
            'password_confirm',
        )

    def validate_full_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError(
                "To'liq ism-familiya kamida 2 ta belgidan iborat bo'lishi kerak."
            )
        return cleaned

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError(
                {'password_confirm': 'Parollar bir-biriga mos kelmadi.'}
            )
        validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')

        # XAVFSIZLIK: yangi foydalanuvchi har doim 'client' bo'ladi!
        user = User.objects.create_user(
            phone_number=validated_data['phone_number'],
            full_name=validated_data.get('full_name', ''),
            password=password,
            role=User.Role.CLIENT,
        )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """SimpleJWT login javobiga access/refresh tokenlar bilan birga user obyektini ham qo'shadi."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['phone_number'] = user.phone_number
        token['role'] = user.role
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user, context=self.context).data
        return data


class LogoutSerializer(serializers.Serializer):
    """Chiqish (logout) paytida refresh tokenni qora ro'yxatga (blacklist) qo'shadi."""

    refresh = serializers.CharField()

    def save(self, **kwargs):
        refresh_token = self.validated_data['refresh']
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            raise serializers.ValidationError(
                {'refresh': "Refresh token yaroqsiz yoki allaqachon bekor qilingan."}
            )
