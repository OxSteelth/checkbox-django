from django import forms
from django.contrib import admin
from blog.models import Post
from ckeditor_uploader.widgets import CKEditorUploadingWidget

class PostAdminForm(forms.ModelForm):
    body = forms.CharField(widget=CKEditorUploadingWidget())
    class Meta:
        model = Post
        fields = (
            'title',
            'subtitle',
            'body',
            'image',
            'published',
            'pub_date',
            'slug',
            'keywords',
            )

class PostAdmin(admin.ModelAdmin):
    list_display = [f.name for f in Post._meta.get_fields() if f.name not in ['body', 'image', 'id']]
    search_fields = ['title','subtitle','slug','keywords']
    form = PostAdminForm

admin.site.register(Post, PostAdmin)