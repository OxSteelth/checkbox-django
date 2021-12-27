from django.urls import path, include
from django.views.generic import ListView, DetailView
from blog.models import Post
from . import views

urlpatterns = [
    path('', views.PostListView.as_view(), name='blog'),
    path('<slug:slug>/', views.PostDetailView.as_view(), name='post'),
]
