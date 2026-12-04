import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import MAX_IMAGE_SIZE
from .models import Project, ProjectImage

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='portfolio_test_media_')


def make_png(name='gambar.png', size=(16, 16), color='red'):
    """Bikin file PNG valid buat test upload."""
    buf = BytesIO()
    Image.new('RGB', size, color).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


def make_oversized(name='gede.jpg'):
    """File yang melebihi batas 2.5 MB (isi nggak penting, ukuran yang dicek duluan)."""
    return SimpleUploadedFile(name, b'x' * (MAX_IMAGE_SIZE + 1), content_type='image/jpeg')


class BatchUploadViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_superuser('admin', 'admin@example.com', 'pass')
        cls.staff_no_perm = User.objects.create_user(
            'tanpaizin', 't@example.com', 'pass', is_staff=True,
        )
        cls.project = Project.objects.create(title='Project Uji', slug='project-uji')

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.ctx = override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
        self.ctx.enable()
        self.addCleanup(self.ctx.disable)
        self.url = reverse('admin:portfolio_project_batch_upload', args=[self.project.pk])

    def test_login_required(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login/', resp.url)

    def test_staff_without_permission_gets_403(self):
        self.client.force_login(self.staff_no_perm)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 403)

    def test_get_renders_form(self):
        self.client.force_login(self.admin)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'batch-upload-form')
        self.assertContains(resp, 'multiple')

    def test_upload_multiple_images_at_once(self):
        self.client.force_login(self.admin)
        resp = self.client.post(self.url, {
            'images': [make_png('satu.png'), make_png('dua.png', color='blue')],
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.project.images.count(), 2)
        names = sorted(self.project.images.values_list('image', flat=True))
        self.assertTrue(all(n.startswith('projects/gallery/') for n in names), names)

        # Isi file yang tersimpan harus masih utuh & bisa dibuka sebagai gambar.
        for obj in self.project.images.all():
            with obj.image.open('rb') as fh:
                img = Image.open(fh)
                img.verify()
            self.assertGreater(obj.image.size, 0)
        # Order lanjutan dari yang sudah ada.
        self.assertEqual(
            sorted(self.project.images.values_list('order', flat=True)), [1, 2],
        )

    def test_upload_appends_after_existing_order(self):
        ProjectImage.objects.create(project=self.project, image=make_png('lama.png'), order=7)
        self.client.force_login(self.admin)
        self.client.post(self.url, {'images': [make_png('baru.png')]})
        new_order = ProjectImage.objects.exclude(order=7).get().order
        self.assertEqual(new_order, 8)

    def test_reject_file_over_2_5mb(self):
        self.client.force_login(self.admin)
        resp = self.client.post(self.url, {'images': [make_oversized()]})
        self.assertEqual(resp.status_code, 200)  # render ulang, bukan redirect
        self.assertEqual(self.project.images.count(), 0)
        self.assertContains(resp, 'kebesaran')

    def test_reject_non_image_file(self):
        self.client.force_login(self.admin)
        bukan_gambar = SimpleUploadedFile('catatan.txt', b'halo', content_type='text/plain')
        resp = self.client.post(self.url, {'images': [bukan_gambar]})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.project.images.count(), 0)
        self.assertContains(resp, 'bukan file gambar yang valid')

    def test_reject_empty_submission(self):
        self.client.login(username='admin', password='pass')
        resp = self.client.post(self.url, {})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.project.images.count(), 0)
        self.assertContains(resp, 'This field is required')

    def test_valid_file_at_exact_limit_accepted(self):
        """File pas di 2.5 MB harus diterima (batasnya eksklusif di atas)."""
        buf = BytesIO()
        Image.new('RGB', (64, 64), 'green').save(buf, format='PNG')
        payload = buf.getvalue()
        if len(payload) < MAX_IMAGE_SIZE:
            payload = payload + b'\0' * (MAX_IMAGE_SIZE - len(payload))
        else:
            self.skipTest('PNG kecil ternyata lebih besar dari batas')
        self.client.force_login(self.admin)
        resp = self.client.post(self.url, {
            'images': [SimpleUploadedFile('pas.png', payload, content_type='image/png')],
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.project.images.count(), 1)

    def test_link_visible_on_change_form(self):
        self.client.force_login(self.admin)
        resp = self.client.get(
            reverse('admin:portfolio_project_change', args=[self.project.pk]),
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.url)

    def test_batch_total_over_2_5mb_still_accepted(self):
        """Banyak file (< 2.5 MB masing-masing) tapi total > 2.5 MB tetap diterima.

        Memastikan Django tidak menolak request karena ukuran total body.
        """
        def padded_png(name, target=2_000_000):
            buf = BytesIO()
            Image.new('RGB', (32, 32), 'purple').save(buf, format='PNG')
            payload = buf.getvalue()
            if len(payload) < target:
                payload += b'\0' * (target - len(payload))
            return SimpleUploadedFile(name, payload, content_type='image/png')

        self.client.force_login(self.admin)
        resp = self.client.post(self.url, {
            'images': [padded_png('a.png'), padded_png('b.png'), padded_png('c.png')],
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.project.images.count(), 3)
