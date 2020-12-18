from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='customers_home'),
    # Missing data
    path('estimate/<str:pk>/', views.estimate, name='estimate'),
    path('update/<str:pk>/', views.update, name='update'),
    # Metering event notifications
    path('deleteEventNotification/<str:pk>/', views.deleteEventNotification, name='deleteEventNotification'),
    path('updateEventNotification/<str:pk>/', views.updateEventNotification, name='updateEventNotification'),
    # Create customers and raising invoices
    path('createNewCustomer/', views.createNewCustomer, name='createNewCustomer'),
    path('raiseInvoices/', views.raiseInvoices, name='raiseInvoices'),

]
