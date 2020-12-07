from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='network_home'),

    path('create_eiep1/', views.create_eiep1, name='create_eiep1'),
    path('create_eiep3/', views.create_eiep3, name='create_eiep3'),
    path('export_eiep1/', views.export_eiep1, name='export_eiep1'),
    path('export_eiep3/', views.export_eiep3, name='export_eiep3'),
    path('send_eiep1/', views.send_eiep1, name='send_eiep1'),
    path('send_eiep3/', views.send_eiep3, name='send_eiep3'),    
    path('delete_eiep1/', views.delete_eiep1, name='delete_eiep1'),
    path('delete_eiep3/', views.delete_eiep3, name='delete_eiep3'),

    path('update_network_categories/', views.update_network_categories, name='update_network_categories'),
    path('update_network_components/', views.update_network_components, name='update_network_components'),

    path('deleteNetNotification/<str:pk>/', views.deleteNetNotification, name='deleteNetNotification'),
    path('updateNetNotification/<str:pk>/', views.updateNetNotification, name='updateNetNotification'),

]
