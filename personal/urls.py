from django.urls import path, include
from . import views
from rest_framework import routers

router = routers.SimpleRouter()

urlpatterns = [
    path('', views.index, name='index'),
    path('prices/', views.prices, name='prices'),
    path('outages/', views.outages, name='outages'),
    path('legals/terms/', views.terms, name='terms'),
    path('legals/privacy/', views.privacy, name='privacy'),
    path('contact/', views.contact, name='contact'),
    path('join/', views.join, name='join'),
    path('join/select_property/', views.select_property, name='select_property'),
    path('join/select_property/signup/', views.signup, name='signup'),

    path('account/', views.account, name='account'),
    path('account/api_data/', views.api_data, name='api_data'),

]

urlpatterns += router.urls