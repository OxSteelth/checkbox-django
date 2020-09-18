from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='index'),
    path('ntswitch/', views.NTSwitchReq, name='ntswitch'),
    path('answitch/', views.ANSwitchReq, name='answitch'),
    path('nwswitch/', views.NWSwitchReq, name='nwswitch'),
    path('awswitch/', views.AWSwitchReq, name='awswitch'),
    path('acswitch/', views.ACSwitchReq, name='acswitch'),
    path('csswitch/', views.CSSwitchReq, name='csswitch'),
    path('rrswitch/', views.RRSwitchReq, name='rrswitch'),

]