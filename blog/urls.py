from django.urls import path, include
from django.views.generic import ListView, DetailView
from blog.models import Post
from .views import *

urlpatterns = [
    path('', PostListView.as_view(), name='blog'),
    path('<slug:slug>/', PostDetailView.as_view(), name='post'),

    path('api/posts/', PostListAPIView.as_view(), name='list'),
    path('api/posts/<slug:slug>/', PostDetailAPIView.as_view(), name='detail'),
]
