from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='network_home'),

    path('create_eiep1/', views.create_eiep1, name='create_eiep1'),
    path('create_eiep3/', views.create_eiep3, name='create_eiep3'),
    path('create_eiep4/', views.create_eiep4, name='create_eiep4'),

    path('export_eiep1/', views.export_eiep1, name='export_eiep1'),
    path('export_eiep3/', views.export_eiep3, name='export_eiep3'),
    path('export_eiep4/', views.export_eiep4, name='export_eiep4'),

    path('send_eiep1/', views.send_eiep1, name='send_eiep1'),
    path('send_eiep3/', views.send_eiep3, name='send_eiep3'),
    path('send_eiep4/', views.send_eiep4, name='send_eiep4'),

    path('delete_eiep1/', views.delete_eiep1, name='delete_eiep1'),
    path('delete_eiep3/', views.delete_eiep3, name='delete_eiep3'),
    path('delete_eiep4/<str:pk>', views.delete_eiep4, name='delete_eiep4'),

    path('deleteNetNotification/<str:pk>/', views.deleteNetNotification, name='deleteNetNotification'),
    path('updateNetNotification/<str:pk>/', views.updateNetNotification, name='updateNetNotification'),

]
