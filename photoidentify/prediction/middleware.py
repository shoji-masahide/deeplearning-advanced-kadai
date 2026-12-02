from django.conf import settings
from django.http import HttpResponse

class UploadSizeLimitMiddleware:
    """POSTの本文サイズを、フォーム解析やCSRF検証より先に確認する。"""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == 'POST':
            try:
                size = int(request.META.get('CONTENT_LENGTH') or '0')
            except ValueError:
                return HttpResponse('不正なリクエストです。', status=400)
            if size < 0:
                return HttpResponse('不正なリクエストです。', status=400)
            if size > settings.MAX_REQUEST_BYTES:
                return HttpResponse('画像は5MiB以下にしてください。', status=413)
        return self.get_response(request)
