from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('hhrvols/', views.hhrvols, name='hhrvols'),
    path('icpdays/', views.icpdays, name='icpdays'),
    path('billed/', views.billed, name='billed'),
    path('hhraggr/', views.hhraggr, name='hhraggr'),

]
