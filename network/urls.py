from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='network_home'),
    
    path('create_eiep1/', views.create_eiep1, name='create_eiep1'),



    path('export_eiep1/', views.export_eiep1, name='export_eiep1'),
    
    
    path('send_eiep1/', views.send_eiep1, name='send_eiep1'),
    
    
    
    path('delete_eiep1/', views.delete_eiep1, name='delete_eiep1'),


]
