from django.db import models

# Class is table, element is column, and data constraints
# https://docs.djangoproject.com/en/3.1/ref/models/fields/

class Post(models.Model):
    title = models.CharField(max_length=140)
    subtitle = models.CharField(max_length=140)
    body = models.TextField()
    date = models.DateTimeField()

    def __str__(self):
        return self.title