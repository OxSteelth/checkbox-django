from django.shortcuts import render
from blog.models import Post
from django.views.generic import ListView, DetailView

# Create your views here.
class PostListView(ListView):
    queryset=Post.objects.filter(published=True).order_by("-pub_date")[:25]
    template_name="blog/blog.html"

    def get_context_data(self, **kwargs):
        context = super(PostListView, self).get_context_data(**kwargs)
        context['seo_title'] = '3T POWER NZ | Blog '
        context['seo_description'] = 'A simple, transparent, secure service that prioritises customers first. Contact us know to find out more.'

        return context


class PostDetailView(DetailView):
    model=Post
    template_name='blog/post.html'

    def get_context_data(self, **kwargs):
        context = super(PostDetailView, self).get_context_data(**kwargs)
        context['seo_title'] = '3T POWER NZ | Blog Post : ' + self.object.title
        context['seo_description'] = self.object.subtitle

        return context
