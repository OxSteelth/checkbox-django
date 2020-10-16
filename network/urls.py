from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='network_home'),
    
    path('create_eiep1/', views.create_eiep1, name='create_eiep1'),

]
