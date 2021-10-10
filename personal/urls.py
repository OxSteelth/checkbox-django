from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('prices/', views.prices, name='prices'),
    path('outages/', views.outages, name='outages'),
    path('legals/terms/', views.terms, name='terms'),
    path('legals/privacy/', views.privacy, name='privacy'),
    path('contact/', views.contact, name='contact'),
    path('join/', views.join, name='join'),
    path('join/select_property/', views.select_property, name='select_property'),
    # path('join/select_property/signup/', views.signup, name='signup'),

    path('account/', views.account, name='account'),
    # API views
    path('account/api_data/', views.api_data, name='api_data'),
    path('api/property_search/', views.property_search, name='property_search'),
    path('api/check_icp/', views.check_icp, name='check_icp'),


]