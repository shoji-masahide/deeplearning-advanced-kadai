"""AIモデルを読み込まず、Django側の処理だけを検証する。"""
from io import BytesIO
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from PIL import Image

@override_settings(SECURE_SSL_REDIRECT=False, ALLOWED_HOSTS=['testserver'])
class PredictionTests(SimpleTestCase):
    def test_get_form(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'multipart/form-data')
        self.assertNotContains(response, 'name="img_data"')

    def test_invalid_upload(self):
        bad = SimpleUploadedFile('invalid.png', b'not an image', 'image/png')
        with patch('prediction.views.classify') as classify:
            response = self.client.post('/', {'image': bad})
            self.assertEqual(response.status_code, 400)
            classify.assert_not_called()

    def test_prediction_render(self):
        buffer = BytesIO()
        Image.new('RGB', (32, 32), 'orange').save(buffer, format='PNG')
        image = SimpleUploadedFile('sample.png', buffer.getvalue(), 'image/png')
        fake = [('id1', 'orange', 0.8), ('id2', 'lemon', 0.1),
                ('id3', 'banana', 0.05), ('id4', 'pear', 0.03), ('id5', 'apple', 0.02)]
        with patch('prediction.views.classify', return_value=(fake, 'data:image/jpeg;base64,AAA=')):
            response = self.client.post('/', {'image': image})
            self.assertEqual(response.status_code, 200)
            for _, label, _ in fake:
                self.assertContains(response, label)
            self.assertContains(response, 'data:image/jpeg;base64,AAA=')

    def test_large_request(self):
        response = self.client.generic('POST', '/', b'', CONTENT_LENGTH=str(8 * 1024**2))
        self.assertEqual(response.status_code, 413)
