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
    # Customer accounts
    path('raiseInvoices/', views.raiseInvoices, name='raiseInvoices'),

]

admin.site.site_header = 'Tensor NZ Ltd'
admin.site.site_title = 'CheckBox'
admin.site.site_url = '/'