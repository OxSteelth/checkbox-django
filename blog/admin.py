from django.contrib import admin
from blog.models import Post

class PostAdmin(admin.ModelAdmin):
    list_display = [f.name for f in Post._meta.get_fields() if f.name not in ['body', 'image', 'id']]

admin.site.register(Post, PostAdmin)