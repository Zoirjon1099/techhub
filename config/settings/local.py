from decouple import Csv, config
from .base import *  # noqa: F401, F403

DEBUG = config('DEBUG', default=True, cast=bool)

ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='127.0.0.1,localhost,0.0.0.0,testserver',
    cast=Csv(),
)

# Lokal dasturlash paytida istalgan portdagi Frontend ulana olishi uchun
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default='http://127.0.0.1:8000,http://localhost:8000',
    cast=Csv(),
)

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
