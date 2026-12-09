from rest_framework.throttling import AnonRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    """Parol tanlash (brute-force) hujumlariga qarshi login so'rovlarini cheklaydi."""

    scope = 'auth_login'


class RegisterRateThrottle(AnonRateThrottle):
    """Soxta akkauntlar (spam) ochishga qarshi ro'yxatdan o'tish so'rovlarini cheklaydi."""

    scope = 'auth_register'
