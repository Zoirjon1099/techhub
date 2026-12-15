import os
from io import BytesIO
from urllib.parse import urljoin

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.crypto import get_random_string
from django.utils.encoding import filepath_to_uri
from PIL import Image, ImageOps

from .models import StoredFile

# Bepul bazada joy cheklangan: katta rasmlar shu o'lchamgacha kichraytiriladi
MAX_SIDE = 1400
MAX_BYTES = 400 * 1024
SHRINKABLE = {'JPEG', 'PNG', 'WEBP'}


def shrink_image(data):
    """Katta rasmni kichraytiradi. Rasm bo'lmasa yoki foyda bermasa, aslini qaytaradi."""
    try:
        with Image.open(BytesIO(data)) as source:
            fmt = source.format
            if fmt not in SHRINKABLE or getattr(source, 'is_animated', False):
                return data
            if max(source.size) <= MAX_SIDE and len(data) <= MAX_BYTES:
                return data
            image = ImageOps.exif_transpose(source)
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            out = BytesIO()
            options = {'optimize': True} if fmt == 'PNG' else {'quality': 85}
            image.save(out, format=fmt, **options)
    except (OSError, ValueError, Image.DecompressionBombError):
        return data
    result = out.getvalue()
    return result if len(result) < len(data) else data


class DatabaseStorage(Storage):
    """Fayllarni diskda emas, PostgreSQL jadvalida (StoredFile) saqlaydi."""

    def get_available_name(self, name, max_length=None):
        # Tasodifiy qo'shimcha: nom takrorlanmaydi va mijoz yuklagan rasm manzilini taxmin qilib bo'lmaydi
        root, ext = os.path.splitext(name)
        return super().get_available_name(f'{root}_{get_random_string(12)}{ext.lower()}', max_length)

    def _open(self, name, mode='rb'):
        if mode != 'rb':
            raise ValueError("DatabaseStorage faylni faqat o'qish uchun ochadi.")
        try:
            stored = StoredFile.objects.get(name=name)
        except StoredFile.DoesNotExist as exc:
            raise FileNotFoundError(name) from exc
        return ContentFile(bytes(stored.content), name=name)

    def _save(self, name, content):
        content.seek(0)
        data = content.read()
        if isinstance(data, str):
            data = data.encode()
        data = shrink_image(data)
        StoredFile.objects.create(name=name, content=data, size=len(data))
        return name

    def delete(self, name):
        StoredFile.objects.filter(name=name).delete()

    def exists(self, name):
        return StoredFile.objects.filter(name=name).exists()

    def missing(self, names):
        """Berilgan nomlardan bazada yo'qlarini bitta so'rov bilan topadi."""
        names = set(names)
        return names - set(StoredFile.objects.filter(name__in=names).values_list('name', flat=True))

    def size(self, name):
        size = StoredFile.objects.filter(name=name).values_list('size', flat=True).first()
        if size is None:
            raise FileNotFoundError(name)
        return size

    def url(self, name):
        return urljoin(settings.MEDIA_URL, filepath_to_uri(name).lstrip('/'))
