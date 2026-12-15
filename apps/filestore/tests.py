from io import BytesIO

from django.core.files.base import ContentFile
from django.http import Http404
from django.test import RequestFactory, TestCase
from PIL import Image

from .models import StoredFile
from .storage import MAX_SIDE, DatabaseStorage
from .views import serve_stored_file


def make_image(size=(40, 30), fmt='PNG', noise=False):
    image = Image.effect_noise(size, 90).convert('RGB') if noise else Image.new('RGB', size, '#00625b')
    out = BytesIO()
    image.save(out, format=fmt, **({'quality': 98} if fmt == 'JPEG' else {}))
    return out.getvalue()


class DatabaseStorageTests(TestCase):
    def setUp(self):
        self.storage = DatabaseStorage()

    def test_file_survives_in_database(self):
        data = make_image()
        name = self.storage.save('items/telefon.png', ContentFile(data))

        self.assertTrue(self.storage.exists(name))
        self.assertEqual(self.storage.open(name).read(), data)
        self.assertEqual(self.storage.size(name), len(data))
        self.assertEqual(self.storage.url(name), f'/media/{name}')

    def test_same_filename_never_overwrites(self):
        first = self.storage.save('items/a.png', ContentFile(make_image()))
        second = self.storage.save('items/a.png', ContentFile(make_image((50, 50))))

        self.assertNotEqual(first, second)
        self.assertEqual(StoredFile.objects.count(), 2)

    def test_name_fits_image_field(self):
        name = self.storage.save(f'items/{"x" * 200}.png', ContentFile(make_image()), max_length=100)
        self.assertLessEqual(len(name), 100)
        self.assertTrue(name.endswith('.png'))

    def test_big_photo_is_shrunk(self):
        data = make_image((2400, 1800), 'JPEG', noise=True)
        name = self.storage.save('items/katta.jpg', ContentFile(data))

        saved = self.storage.open(name).read()
        self.assertLess(len(saved), len(data))
        self.assertEqual(Image.open(BytesIO(saved)).size, (MAX_SIDE, 1050))

    def test_delete_and_missing(self):
        name = self.storage.save('items/b.png', ContentFile(make_image()))
        self.storage.delete(name)
        self.assertFalse(self.storage.exists(name))
        with self.assertRaises(FileNotFoundError):
            self.storage.open(name)


class ServeStoredFileTests(TestCase):
    def test_serves_image(self):
        data = make_image()
        name = DatabaseStorage().save('items/c.png', ContentFile(data))
        response = serve_stored_file(RequestFactory().get('/'), path=name)

        self.assertEqual(response.content, data)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertIn('public', response['Cache-Control'])

    def test_order_photo_is_not_publicly_cached(self):
        name = DatabaseStorage().save('orders/attachments/d.png', ContentFile(make_image()))
        response = serve_stored_file(RequestFactory().get('/'), path=name)
        self.assertIn('private', response['Cache-Control'])

    def test_non_image_is_downloaded(self):
        name = DatabaseStorage().save('items/x.html', ContentFile(b'<script>1</script>'))
        response = serve_stored_file(RequestFactory().get('/'), path=name)
        self.assertEqual(response['Content-Type'], 'application/octet-stream')
        self.assertEqual(response['Content-Disposition'], 'attachment')

    def test_missing_file_is_404(self):
        with self.assertRaises(Http404):
            serve_stored_file(RequestFactory().get('/'), path='items/yoq.png')
