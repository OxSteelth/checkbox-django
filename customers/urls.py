from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='customers_home'),
    path('estimate/<str:pk>/', views.estimate, name='estimate'),
    path('update/<str:pk>/', views.update, name='update'),

    path('deleteNotification/<str:pk>/', views.deleteNotification, name='deleteNotification'),
    path('updateNotification/<str:pk>/', views.updateNotification, name='updateNotification'),

]
