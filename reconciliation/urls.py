from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='reconciliation_home'),

    path('create_hhrvols/', views.create_hhrvols, name='create_hhrvols'),
    path('create_icpdays/', views.create_icpdays, name='create_icpdays'),
    path('create_billed/', views.create_billed, name='create_billed'),
    path('create_hhraggr/', views.create_hhraggr, name='create_hhraggr'),

    path('delete_icpdays/<str:pk>', views.delete_icpdays, name='delete_icpdays'),
    path('delete_billed/<str:pk>', views.delete_billed, name='delete_billed'),
    path('delete_hhraggr/<str:pk>', views.delete_hhraggr, name='delete_hhraggr'),
    
]
