import os

from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

MAX_IMAGE_SIZE_MB = 2
MAX_IMAGE_SIZE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}


def validate_image_file(image_file):
    """Yuklanadigan rasm hajmi (<= 2MB), kengaytmasi va haqiqiy rasm ekanini tekshiradi."""
    if image_file is None:
        return image_file

    if image_file.size > MAX_IMAGE_SIZE_BYTES:
        raise serializers.ValidationError(
            f"Rasm hajmi {MAX_IMAGE_SIZE_MB} MB dan oshmasligi kerak. "
            f"Siz yuklagan fayl: {image_file.size / (1024 * 1024):.2f} MB."
        )

    ext = os.path.splitext(image_file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise serializers.ValidationError(
            "Faqat JPG, JPEG, PNG yoki WEBP formatidagi rasmlarni yuklash mumkin."
        )

    try:
        image_file.seek(0)
        with Image.open(image_file) as img:
            img_format = (img.format or '').upper()
            img.verify()
        image_file.seek(0)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        raise serializers.ValidationError(
            "Yuklangan fayl buzilgan yoki haqiqiy rasm emas."
        )

    if img_format not in ALLOWED_IMAGE_FORMATS:
        raise serializers.ValidationError(
            f"Ruxsat etilmagan rasm formati ({img_format}). Faqat JPEG, PNG yoki WEBP yuklang."
        )

    return image_file
