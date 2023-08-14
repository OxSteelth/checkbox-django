from django.contrib.sitemaps import Sitemap
from django.shortcuts import reverse
import datetime
from blog.models import Post

class StaticViewSitemap(Sitemap):
    # Sitemap for static pages
    changefreq = "daily"
    priority = 0.5
    protocol = 'https'
    lastmod = datetime.datetime.now()

    def items(self):
        return['index','about','home','business','prices','outages','complaints','legals','terms','consumer','privacy','contact','join','select_property','blog']
    
    def location(self, item):
        return reverse(item)


class PostSitemap(Sitemap):
        changefreq = "weekly"
        priority = 0.5
        protocol = 'https'

        def items(self):
                return Post.objects.filter(published=True)

        def lastmod(self, obj):
                return obj.last_modified