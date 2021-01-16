from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('personal.urls')),
    path('customers/', include('customers.urls')),
    path('switching/', include('switching.urls')),
    path('reconciliation/', include('reconciliation.urls')),
    path('network/', include('network.urls')),
    path('blog/', include('blog.urls')),
    path('utils/', include('utils.urls')),
]

urlpatterns += [
    path('accounts/', include('django.contrib.auth.urls')),
]

