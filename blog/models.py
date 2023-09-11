from django.db import models
from datetime import datetime
from django.shortcuts import reverse
from django.utils.text import slugify

from ckeditor.fields import RichTextField

# Class is table, element is column, and data constraints
# https://docs.djangoproject.com/en/3.1/ref/models/fields/

class Post(models.Model):
    title = models.CharField(max_length=60, unique=True)
    subtitle = models.CharField(max_length=160)
    body = RichTextField()
    image = models.ImageField(blank=True, null=True, upload_to='blog/img')
    published = models.BooleanField(default=False)

    pub_date = models.DateTimeField(blank=True, null=True, default=datetime.now)
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    slug = models.SlugField(max_length=255, null=True, blank=True)
    keywords = models.CharField(max_length=140, blank=True, null=True)

    def save(self, *args, **kwargs):
        """
        Set publish date to the date when post's published status is switched to True, 
        reset the date if post is unpublished
        """
        if self.published and self.pub_date is None:
            self.pub_date = datetime.now()
        elif not self.published and self.pub_date is not None:
            self.pub_date = None
        
        self.slug = slugify(self.title)

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        
        return reverse('post', kwargs={'slug': self.slug})
        
        # return f'/blog/{self.slug}'