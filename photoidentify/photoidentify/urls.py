from django.urls import path
from prediction.views import predict

# トップページのGET・POSTをpredict関数に渡す。
urlpatterns = [path('', predict, name='predict')]
