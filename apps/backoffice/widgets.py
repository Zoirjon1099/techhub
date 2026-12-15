import re
from decimal import InvalidOperation

from django import forms

from .formats import group_digits


class MoneyInput(forms.TextInput):
    """Summani '5 739 000' ko'rinishida ko'rsatadi va shunday yozilganini ham qabul qiladi."""

    def __init__(self, attrs=None):
        super().__init__(
            {'inputmode': 'decimal', 'autocomplete': 'off', 'data-money': '', **(attrs or {})}
        )

    def format_value(self, value):
        if value is None or value == '':
            return ''
        try:
            return group_digits(value)
        except (InvalidOperation, ValueError, OverflowError):
            return str(value)  # xato kiritilgan matn o'zgarmay qaytadi

    def value_from_datadict(self, data, files, name):
        value = super().value_from_datadict(data, files, name)
        if not isinstance(value, str):
            return value
        value = re.sub(r'\s', '', value)
        if re.fullmatch(r'\d{1,3}([.,]\d{3})+', value):  # 125,000 yoki 5.739.000
            return re.sub(r'[.,]', '', value)
        return value.replace(',', '.')


class ImageInput(forms.ClearableFileInput):
    """Rasm ustiga bosib yangisini tanlash; tanlangani darhol ko'rinadi."""

    template_name = 'backoffice/widgets/image_input.html'

    def __init__(self, attrs=None):
        # HEIC ro'yxatda yo'q: iPhone rasmni o'zi JPEG ga o'girib beradi
        super().__init__({'accept': 'image/jpeg,image/png,image/webp', **(attrs or {})})


class LocalDateTimeInput(forms.DateTimeInput):
    """Telefon va brauzerning o'z sana-vaqt tanlagichi."""

    input_type = 'datetime-local'

    def __init__(self, attrs=None):
        super().__init__(attrs, format='%Y-%m-%dT%H:%M')
