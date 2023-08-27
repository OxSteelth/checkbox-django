from django.shortcuts import render
from blog.models import Post
from django.views.generic import ListView, DetailView
from django.utils.safestring import mark_safe
from django.utils.html import escape

from rest_framework import generics
from .serializers import PostSerializer
from rest_framework.permissions import IsAuthenticatedOrReadOnly

class PostListAPIView(generics.ListAPIView):
    queryset = Post.objects.all().order_by('-pub_date')
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class PostDetailAPIView(generics.RetrieveAPIView):
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'

# Create your views here.
class PostListView(ListView):
    queryset=Post.objects.filter(published=True).order_by("-pub_date")[:25]
    template_name="blog/blog.html"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super(PostListView, self).get_context_data(**kwargs)
        context['seo_title'] = 'Read our blog | Tensor NZ'
        context['seo_description'] = 'A simple, transparent, secure service that prioritises customers first. Contact us now to find out more.'        
        return context


class PostDetailView(DetailView):
    model=Post
    template_name='blog/post.html'

    def get_context_data(self, **kwargs):
        context = super(PostDetailView, self).get_context_data(**kwargs)
        context['seo_title'] = escape(self.object.title + ' | Tensor NZ')
        context['seo_description'] = escape(self.object.subtitle)
        context['seo_keywords'] = escape(self.object.keywords)

        context['og_title'] = escape(self.object.title + ' | Tensor NZ')
        context['og_description'] = escape(self.object.subtitle)
        
        context['twitter_title'] = escape(self.object.title + ' | Tensor NZ')
        context['twitter_description'] = escape(self.object.subtitle)

        if self.object.image:
            context['og_img'] = self.object.image.url
            context['twitter_img'] = self.object.image.url
        else:
            context['og_img'] = None
            context['twitter_img'] = None

        return context
