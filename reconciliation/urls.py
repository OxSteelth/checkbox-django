from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='reconciliation_home'),

    path('create_hhrvols/', views.create_hhrvols, name='create_hhrvols'),
    path('create_icpdays/', views.create_icpdays, name='create_icpdays'),
    path('create_billed/', views.create_billed, name='create_billed'),
    path('create_hhraggr/', views.create_hhraggr, name='create_hhraggr'),

    path('delete_hhrvols/', views.delete_hhrvols, name='delete_hhrvols'),
    path('delete_icpdays/<str:pk>', views.delete_icpdays, name='delete_icpdays'),
    path('delete_billed/<str:pk>', views.delete_billed, name='delete_billed'),
    path('delete_hhraggr/<str:pk>', views.delete_hhraggr, name='delete_hhraggr'),
    
    path('export_hhrvols/', views.export_hhrvols, name='export_hhrvols'),
    path('export_icpdays/', views.export_icpdays, name='export_icpdays'),
    path('export_billed/', views.export_billed, name='export_billed'),
    path('export_hhraggr/', views.export_hhraggr, name='export_hhraggr'),

    path('send_hhrvols/', views.send_hhrvols, name='send_hhrvols'),
    path('send_icpdays/', views.send_icpdays, name='send_icpdays'),
    path('send_billed/', views.send_billed, name='send_billed'),
    path('send_hhraggr/', views.send_hhraggr, name='send_hhraggr'),

    path('deleteRecNotification/<str:pk>/', views.deleteRecNotification, name='deleteRecNotification'),
    path('updateRecNotification/<str:pk>/', views.updateRecNotification, name='updateRecNotification'),


]
