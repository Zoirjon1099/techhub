from django.db import models


class StoredFile(models.Model):
    """Yuklangan fayl (rasm) tarkibi. Diski doimiy bo'lmagan hosting (Render) uchun."""

    name = models.CharField(max_length=255, unique=True, verbose_name='Fayl yo\'li')
    content = models.BinaryField(verbose_name='Tarkibi')
    size = models.PositiveIntegerField(verbose_name='Hajmi (bayt)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Yuklangan vaqti')

    class Meta:
        verbose_name = 'Saqlangan fayl'
        verbose_name_plural = 'Saqlangan fayllar'

    def __str__(self):
        return self.name
