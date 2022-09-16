from django.contrib import admin
from django.urls import path, include
from django.contrib.sitemaps.views import sitemap
from .sitemaps import StaticViewSitemap, PostSitemap
from django.views.generic.base import TemplateView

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

    path('sitemap.xml', sitemap, {'sitemaps' : sitemaps}),
    path("robots.txt",TemplateView.as_view(template_name="mysite/robots.txt", content_type="text/plain")),

    path('ckeditor', include('ckeditor_uploader.urls')),
]

urlpatterns += [
    path('accounts/', include('django.contrib.auth.urls')),
]

admin.site.site_header = 'Tensor NZ Ltd'
admin.site.site_title = 'Tensor NZ Ltd'
admin.site.index_title = 'CheckBox Dashboard'
admin.site.enable_nav_sidebar = True
admin.site.site_url = '/'