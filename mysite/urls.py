from django.contrib import admin
from django.urls import path, include
from customers.views import create_invoice
from reconciliation.views import create_billed, create_hhraggr, create_hhrvols, create_icpdays
from network.views import create_eiep1, create_eiep3, create_eiep4
from django.contrib.sitemaps.views import sitemap
from .sitemaps import StaticViewSitemap, PostSitemap

sitemaps = {
    'static': StaticViewSitemap,
    'posts': PostSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('admin/customers/create_invoice/', create_invoice, name='create_invoice'),
    
    path('admin/reconciliation/create_hhrvols/', create_hhrvols, name='create_hhrvols'),
    path('admin/reconciliation/create_icpdays/', create_icpdays, name='create_icpdays'),
    path('admin/reconciliation/create_billed/', create_billed, name='create_billed'),
    path('admin/reconciliation/create_hhraggr/', create_hhraggr, name='create_hhraggr'),

    path('admin/network/create_eiep1/', create_eiep1, name='create_eiep1'),
    path('admin/network/create_eiep3/', create_eiep3, name='create_eiep3'),
    path('admin/network/create_eiep4/', create_eiep4, name='create_eiep4'),

    path('', include('personal.urls')),
    path('customers/', include('customers.urls')),
    path('switching/', include('switching.urls')),
    path('reconciliation/', include('reconciliation.urls')),
    path('network/', include('network.urls')),
    path('blog/', include('blog.urls')),

    path('sitemap.xml', sitemap, {'sitemaps' : sitemaps}),
]

urlpatterns += [
    path('accounts/', include('django.contrib.auth.urls')),
]

admin.site.site_header = 'Tensor NZ Ltd'
admin.site.site_title = 'Tensor NZ Ltd'
admin.site.index_title = 'CheckBox Dashboard'
admin.site.enable_nav_sidebar = True
admin.site.site_url = '/'