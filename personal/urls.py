from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('prices/', views.prices, name='prices'),
    path('outages/', views.outages, name='outages'),
    path('legals/terms/', views.terms, name='terms'),
    path('legals/privacy/', views.privacy, name='privacy'),
    path('contact/', views.contact, name='contact'),

    # sign up forms
    path('join/', views.join, name='join'),
    path('join/select_property/', views.select_property, name='select_property'),
    path('join/select_property/signup/', views.signup, name='signup'),
    path('customer_payment/<str:pk>/', views.customer_payment, name='customer_payment'),
    path('customer_payment/direct_payment/<str:pk>/', views.direct_payment, name='direct_payment'),
    path('customer_payment/payment_complete/<str:pk>/', views.payment_complete, name='payment_complete'),

    path('account/', views.account, name='account'),
    # API views
    path('account/api_data/', views.api_data, name='api_data'),
    path('api/property_search/', views.property_search, name='property_search'),
    path('api/check_icp/', views.check_icp, name='check_icp'),


]