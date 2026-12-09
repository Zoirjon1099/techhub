from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .permissions import IsAdminOrManager
from .serializers import (
    CustomTokenObtainPairSerializer,
    LogoutSerializer,
    RegisterSerializer,
    UserProfileUpdateSerializer,
    UserSerializer,
)
from .throttles import LoginRateThrottle, RegisterRateThrottle


class RegisterView(generics.CreateAPIView):
    """Yangi mijozni ro'yxatdan o'tkazadi va darhol JWT access/refresh tokenlarini qaytaradi."""

    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (RegisterRateThrottle,)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        refresh['phone_number'] = user.phone_number
        refresh['role'] = user.role

        return Response(
            {
                'message': "Ro'yxatdan muvaffaqiyatli o'tdingiz.",
                'user': UserSerializer(user, context={'request': request}).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    """Telefon raqami va parol orqali JWT tokenlar va profil ma'lumotlarini qaytaradi."""

    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (LoginRateThrottle,)


class LogoutView(APIView):
    """Refresh tokenni qora ro'yxatga kiritib, foydalanuvchini tizimdan chiqaradi."""

    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = LogoutSerializer

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {'detail': 'Tizimdan muvaffaqiyatli chiqdingiz.'},
            status=status.HTTP_200_OK,
        )


class MeView(generics.RetrieveUpdateAPIView):
    """Joriy autentifikatsiyadan o'tgan foydalanuvchining shaxsiy profili."""

    permission_classes = (permissions.IsAuthenticated,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserProfileUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            UserSerializer(instance, context={'request': request}).data,
            status=status.HTTP_200_OK,
        )


class SpecialistListView(generics.ListAPIView):
    """Admin va Menejer buyurtmaga usta biriktirishi uchun faol ustalar ro'yxati."""

    serializer_class = UserSerializer
    permission_classes = (permissions.IsAuthenticated, IsAdminOrManager)
    pagination_class = None

    def get_queryset(self):
        return User.objects.filter(
            role=User.Role.SPECIALIST,
            is_active=True,
        ).order_by('full_name')
