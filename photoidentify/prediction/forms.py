from django import forms
from django.conf import settings
from PIL import Image

class SafeImageField(forms.ImageField):
    """画像のバイト数を確認してからDjango/Pillowの画像検証を行う。"""
    def to_python(self, data):
        if data is not None and getattr(data, 'size', 0) > settings.MAX_IMAGE_BYTES:
            raise forms.ValidationError('画像は5MiB以下にしてください。')
        return super().to_python(data)

# Pillowの巨大画像検出。下のclean_imageでもピクセル数をチェックする。
Image.MAX_IMAGE_PIXELS = settings.MAX_IMAGE_PIXELS

class ImageUploadForm(forms.Form):
    image = SafeImageField(label='Image', widget=forms.ClearableFileInput(
        attrs={'accept': 'image/jpeg,image/png'}
    ))

    def clean_image(self):
        image = self.cleaned_data['image']
        # 拡張子ではなく、Pillowが解析した形式を確認する。
        if image.image.format not in ('JPEG', 'PNG'):
            raise forms.ValidationError('JPEGまたはPNGの画像を選択してください。')
        if image.image.width * image.image.height > settings.MAX_IMAGE_PIXELS:
            raise forms.ValidationError('画像の解像度が大きすぎます。')
        return image
