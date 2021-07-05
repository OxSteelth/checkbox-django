from django.shortcuts import render
from blog.models import Post
from django.views.generic import ListView, DetailView
from django.utils.safestring import mark_safe
from django.utils.html import escape

# Create your views here.
class PostListView(ListView):
    queryset=Post.objects.filter(published=True).order_by("-pub_date")[:25]
    template_name="blog/blog.html"

    def get_context_data(self, **kwargs):
        context = super(PostListView, self).get_context_data(**kwargs)
        context['seo_title'] = 'Blog | 3T POWER NZ'
        context['seo_description'] = 'A simple, transparent, secure service that prioritises customers first. Contact us now to find out more.'        
        return context


class PostDetailView(DetailView):
    model=Post
    template_name='blog/post.html'

    def get_context_data(self, **kwargs):
        context = super(PostDetailView, self).get_context_data(**kwargs)
        context['seo_title'] = escape(self.object.title + ' | 3T POWER NZ')
        context['seo_description'] = escape(self.object.subtitle)
        context['seo_keywords'] = escape(self.object.keywords)

        context['og_title'] = escape(self.object.title + ' | 3T POWER NZ')
        context['og_description'] = escape(self.object.subtitle)
        context['og_img'] = self.object.image.url

        context['twitter_title'] = escape(self.object.title + ' | 3T POWER NZ')
        context['twitter_description'] = escape(self.object.subtitle)
        context['twitter_img'] = self.object.image.url

        return context
