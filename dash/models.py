from django.db import models

# Create your models here.
class Notifications(models.Model):

    category = models.CharField(max_length=32, choices=[
        ('DATA','DATA'),
        ('REGISTRY','REGISTRY'),
        ('REPORTS','REPORTS'),
        ('ACKNOWLEDGEMENTS','ACKNOWLEDGEMENTS'),
        ])
    filename = models.CharField(max_length=50, unique=True)
    date_added = models.DateTimeField()
    status = models.CharField(max_length=32, choices=[
        ('PROCESSING','PROCESSING'),
        ('CHECK','CHECK'),
        ('APPROVED','APPROVED')
        ])
    message = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Notifications"

    def __str__(self):
        return "{}".format(self.filename)