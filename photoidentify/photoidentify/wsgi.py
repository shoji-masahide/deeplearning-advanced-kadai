import os
from django.core.wsgi import get_wsgi_application

# GunicornからDjangoを起動するときの入口。
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'photoidentify.settings')
application = get_wsgi_application()
