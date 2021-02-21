from django.contrib import admin
from .models import *

# Register your models here.
class EIEP1Admin(admin.ModelAdmin):
    list_display = [f.name for f in EIEP1._meta.get_fields()]

admin.site.register(EIEP1, EIEP1Admin)

class EIEP3Admin(admin.ModelAdmin):
    list_display = [f.name for f in EIEP3._meta.get_fields()]

admin.site.register(EIEP3, EIEP3Admin)

class EIEP4Admin(admin.ModelAdmin):
    list_display = [f.name for f in EIEP4._meta.get_fields()]

admin.site.register(EIEP4, EIEP4Admin)

admin.site.register(NetworkNotifications)