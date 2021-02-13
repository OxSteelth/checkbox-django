from django.contrib import admin
from django.urls import path, include

from django.contrib.sitemaps.views import sitemap
from .sitemaps import StaticViewSitemap, PostSitemap

sitemaps = {
    'static': StaticViewSitemap,
    'posts': PostSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('personal.urls')),
    path('customers/', include('customers.urls')),
    path('switching/', include('switching.urls')),
    path('reconciliation/', include('reconciliation.urls')),
    path('network/', include('network.urls')),
    path('blog/', include('blog.urls')),
    path('utils/', include('utils.urls')),

    path('sitemap.xml', sitemap, {'sitemaps' : sitemaps}),
]

urlpatterns += [
    path('accounts/', include('django.contrib.auth.urls')),
]

