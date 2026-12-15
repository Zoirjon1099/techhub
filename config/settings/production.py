from decouple import Csv, config
from .base import *  # noqa: F401, F403

# Production serverda DEBUG har doim False bo'lishi SHART!
DEBUG = False

import dj_database_url

ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv())
# Render avtomatik beradigan host nomi (masalan techhub.onrender.com)
_render_host = config('RENDER_EXTERNAL_HOSTNAME', default='')
if _render_host:
    ALLOWED_HOSTS = [*ALLOWED_HOSTS, _render_host]

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='', cast=Csv())
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='', cast=Csv())
if _render_host:
    CSRF_TRUSTED_ORIGINS = [*CSRF_TRUSTED_ORIGINS, f'https://{_render_host}']

# Bulutli baza (Neon/Render): DATABASE_URL berilsa, DB_* o'rniga ishlatiladi
_database_url = config('DATABASE_URL', default='')
if _database_url:
    DATABASES = {
        'default': dj_database_url.parse(_database_url, conn_max_age=60),
    }

# Frontend (frontend/ papkasi) va statik fayllarni Django ning o'zi (WhiteNoise) uzatadi
WHITENOISE_ROOT = BASE_DIR / 'frontend'  # noqa: F405
WHITENOISE_INDEX_FILE = True
# Render diski har qayta ishga tushganda tozalanadi: bulutli bazada rasmlar ham bazada saqlanadi.
# O'z VPS ingizda (DATABASE_URL siz) rasmlar odatdagidek media/ papkasida qoladi.
MEDIA_IN_DATABASE = bool(_database_url)
STORAGES = {
    'default': {
        'BACKEND': 'apps.filestore.storage.DatabaseStorage'
        if MEDIA_IN_DATABASE
        else 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

# Nginx teskari proksi orqali HTTPS kelayotganini Django ga bildirish
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
