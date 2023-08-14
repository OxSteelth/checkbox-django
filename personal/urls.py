from django.urls import path, include
from . import views
from rest_framework_simplejwt.views import (TokenObtainPairView, TokenRefreshView)

urlpatterns = [
    path('', views.index, name='index'),
    path('about/', views.about, name='about'),
    path('home/', views.home, name='home'),
    path('business/', views.business, name='business'),
    path('prices/', views.prices, name='prices'),
    path('outages/', views.outages, name='outages'),
    path('complaints/', views.complaints, name='complaints'),
    path('legals/', views.legals, name='legals'),
    path('legals/terms/', views.terms, name='terms'),
    path('legals/privacy/', views.privacy, name='privacy'),
    path('legals/consumer/', views.consumer, name='consumer'),
    path('contact/', views.contact, name='contact'),

    # sign up forms
    path('join/', views.join, name='join'),
    path('join/select_property/', views.select_property, name='select_property'),
    path('join/select_property/signup/', views.signup, name='signup'),
    path('customer_payment/<str:pk>/', views.customer_payment, name='customer_payment'),
    path('customer_payment/direct_debit_payment/<str:pk>/', views.direct_debit_payment, name='direct_debit_payment'),
    path('customer_payment/complete_debit/<str:pk>/', views.complete_debit, name='complete_debit'),
    path('customer_payment/complete_credit/<str:pk>/', views.complete_credit, name='complete_credit'),
    path('customer_payment/payment_success/<str:pk>/', views.payment_success, name='payment_success'),

    path('account/', views.account, name='account'),

    # API views
    path('api/account_data/', views.AccountView.as_view(), name='account_data'),
    path('api/property_lookup/', views.property_lookup, name='property_lookup'),
    path('api/confirm_icp/', views.confirm_icp, name='confirm_icp'),

    path('api/token/', TokenObtainPairView.as_view()),
    path('api/token/refresh/', TokenRefreshView.as_view()),
    path('api/user/', views.UserView.as_view()),

]