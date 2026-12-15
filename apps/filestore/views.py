import os

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_safe

from .models import StoredFile

# Brauzerda faqat rasm ochiladi, boshqa turdagi fayl yuklab olinadi
IMAGE_TYPES = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.webp': 'image/webp',
    '.gif': 'image/gif',
}


@require_safe
def serve_stored_file(request, path):
    stored = get_object_or_404(StoredFile, name=path)
    content_type = IMAGE_TYPES.get(os.path.splitext(path)[1].lower())
    response = HttpResponse(bytes(stored.content), content_type=content_type or 'application/octet-stream')
    if content_type is None:
        response['Content-Disposition'] = 'attachment'
    # Har bir yuklashda nom yangi bo'ladi, shuning uchun uzoq muddat keshlash xavfsiz
    visibility = 'private' if path.startswith('orders/') else 'public'
    response['Cache-Control'] = f'{visibility}, max-age=31536000, immutable'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
