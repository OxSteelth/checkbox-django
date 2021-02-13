from django.urls import path, include
from django.views.generic import ListView, DetailView
from blog.models import Post


urlpatterns = [
    path('', ListView.as_view(queryset=Post.objects.filter(published=True).order_by("-pub_date")[:25], template_name="blog/blog.html"), name='blog'),
    path('<slug:slug>', DetailView.as_view(model=Post, template_name='blog/post.html'), name='post'),
]
