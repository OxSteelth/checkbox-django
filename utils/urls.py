from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='utils_home'),

    path('updatepriceplans/', views.updatepriceplans, name='updatepriceplans'),
    path('updatepriceplancomponents/', views.updatepriceplancomponents, name='updatepriceplancomponents'),

    path('update_nsp_table/', views.update_nsp_table, name='update_nsp_table'),
    path('update_loss_category_codes/', views.update_loss_category_codes, name='update_loss_category_codes'),
    path('update_register_content_codes/', views.update_register_content_codes, name='update_register_content_codes'),

    path('update_network_categories/', views.update_network_categories, name='update_network_categories'),
    path('update_network_components/', views.update_network_components, name='update_network_components'),

]
