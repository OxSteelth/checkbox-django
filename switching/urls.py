from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='switching_home'),

    # URL paths for notifications
    path('delete_switchfile/<str:pk>/', views.delete_switchfile, name='delete_switchfile'),
    path('update_switchfile/<str:pk>/', views.update_switchfile, name='update_switchfile'),

    path('delete_rgstfile/<str:pk>/', views.delete_rgstfile, name='delete_rgstfile'),
    path('update_rgstfile/<str:pk>/', views.update_rgstfile, name='update_rgstfile'),


    # URL paths for creating switches
    path('create_ntswitch/<str:pk>/', views.createNTSwitch, name='create_ntswitch'),
    path('create_answitch/<str:pk>/', views.createANSwitch, name='create_answitch'),
    path('create_nwswitch/<str:pk>/', views.createNWSwitch, name='create_nwswitch'),
    path('create_awswitch/<str:pk>/', views.createAWSwitch, name='create_awswitch'),
    path('create_acswitch/<str:pk>/', views.createACSwitch, name='create_acswitch'),
    path('create_csswitch/<str:pk>/', views.createCSSwitch, name='create_csswitch'),
    path('create_rrswitch/<str:pk>/', views.createRRSwitch, name='create_rrswitch'),

    path('create_ntswitch/', views.createNTSwitch, kwargs={'pk': ''}),
    path('create_answitch/', views.createANSwitch, kwargs={'pk': ''}),
    path('create_nwswitch/', views.createNWSwitch, kwargs={'pk': ''}),
    path('create_awswitch/', views.createAWSwitch, kwargs={'pk': ''}),
    path('create_acswitch/', views.createACSwitch, kwargs={'pk': ''}),
    path('create_csswitch/', views.createCSSwitch, kwargs={'pk': ''}),
    path('create_rrswitch/', views.createRRSwitch, kwargs={'pk': ''}),

    # URL paths for updating switches
    path('update_ntswitch/<str:pk>/', views.updateNTSwitch, name='update_ntswitch'),
    path('update_answitch/<str:pk>/', views.updateANSwitch, name='update_answitch'),
    path('update_nwswitch/<str:pk>/', views.updateNWSwitch, name='update_nwswitch'),
    path('update_awswitch/<str:pk>/', views.updateAWSwitch, name='update_awswitch'),
    path('update_acswitch/<str:pk>/', views.updateACSwitch, name='update_acswitch'),
    path('update_csswitch/<str:pk>/', views.updateCSSwitch, name='update_csswitch'),
    path('update_rrswitch/<str:pk>/', views.updateRRSwitch, name='update_rrswitch'),

    # URL paths for deleting switches
    path('delete_ntswitch/<str:pk>/', views.deleteNTSwitch, name='delete_ntswitch'),
    path('delete_answitch/<str:pk>/', views.deleteANSwitch, name='delete_answitch'),
    path('delete_nwswitch/<str:pk>/', views.deleteNWSwitch, name='delete_nwswitch'),
    path('delete_awswitch/<str:pk>/', views.deleteAWSwitch, name='delete_awswitch'),
    path('delete_acswitch/<str:pk>/', views.deleteACSwitch, name='delete_acswitch'),
    path('delete_csswitch/<str:pk>/', views.deleteCSSwitch, name='delete_csswitch'),
    path('delete_rrswitch/<str:pk>/', views.deleteRRSwitch, name='delete_rrswitch'),

    # URL paths for exporting switches
    path('export_ntswitch/', views.export_ntswitch, name='export_ntswitch'),
    path('export_answitch/', views.export_answitch, name='export_answitch'),
    path('export_nwswitch/', views.export_nwswitch, name='export_nwswitch'),
    path('export_awswitch/', views.export_awswitch, name='export_awswitch'),
    path('export_acswitch/', views.export_acswitch, name='export_acswitch'),
    path('export_csswitch/', views.export_csswitch, name='export_csswitch'),
    path('export_rrswitch/', views.export_rrswitch, name='export_rrswitch'),

    # URL paths for sending switches
    path('send_ntswitch/', views.send_ntswitch, name='send_ntswitch'),
    path('send_answitch/', views.send_answitch, name='send_answitch'),
    path('send_nwswitch/', views.send_nwswitch, name='send_nwswitch'),
    path('send_awswitch/', views.send_awswitch, name='send_awswitch'),
    path('send_acswitch/', views.send_acswitch, name='send_acswitch'),
    path('send_csswitch/', views.send_csswitch, name='send_csswitch'),
    path('send_rrswitch/', views.send_rrswitch, name='send_rrswitch'),

]