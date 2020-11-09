from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('prices/', views.prices, name='prices'),
    path('legals/', views.legals, name='legals'),
    path('legals/terms/', views.terms, name='terms'),
    path('legals/privacy/', views.privacy, name='privacy'),
    path('contact/', views.contact, name='contact'),
]
