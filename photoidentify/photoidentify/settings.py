"""Djangoの設定：ローカルとHerokuで同じコードを使う。"""
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

# manage.py が置かれているディレクトリ
BASE_DIR = Path(__file__).resolve().parent.parent

# 本番では環境変数を設定する。DEBUGは明示的にTrueにしたときだけ有効。
DEBUG = os.getenv('DJANGO_DEBUG', 'False').lower() == 'true'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-local-classroom-only-never-use-in-production'
    else:
        raise ImproperlyConfigured('DJANGO_SECRET_KEY を設定してください。')

ALLOWED_HOSTS = [host.strip() for host in os.getenv(
    'DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1'
).split(',') if host.strip()]

# 今回はDB・認証・管理画面を使わない。
INSTALLED_APPS = ['prediction']
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'prediction.middleware.UploadSizeLimitMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'photoidentify.urls'
WSGI_APPLICATION = 'photoidentify.wsgi.application'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': ['django.template.context_processors.request']},
}]
DATABASES = {}  # 画像や履歴を保存しないのでDB接続は不要
LANGUAGE_CODE = 'ja'
TIME_ZONE = 'Asia/Tokyo'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# HerokuのルーターでHTTPSを終端する（Heroku以外では信頼できるプロキシに限る）。
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True  # 今回セッションは使用しない
    SECURE_HSTS_SECONDS = 300  # デモ用の短いHSTS。長期公開時は別途検討
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_HSTS_PRELOAD = False
X_FRAME_OPTIONS = 'DENY'

# 大きなリクエストと画像によるメモリ消費を抑える。
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
MAX_REQUEST_BYTES = MAX_IMAGE_BYTES + 64 * 1024  # multipartの付加情報を含む
DATA_UPLOAD_MAX_MEMORY_SIZE = 128 * 1024  # 通常のフォーム文字列の上限
DATA_UPLOAD_MAX_NUMBER_FIELDS = 20
DATA_UPLOAD_MAX_NUMBER_FILES = 1
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

# 学習済みVGG16から変換した推論用モデルとカテゴリ辞書。
MODEL_PATH = BASE_DIR / 'prediction' / 'models' / 'vgg16_int8.tflite'
LABEL_PATH = BASE_DIR / 'prediction' / 'models' / 'keras_cache' / 'models' / 'imagenet_class_index.json'

# Heroku logs --tail で推論時間やエラーを確認する。
LOGGING = {
    'version': 1, 'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'loggers': {'prediction': {'handlers': ['console'], 'level': 'INFO', 'propagate': False}},
}
