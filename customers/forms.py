from django import forms
from .models import *
from django.core.validators import FileExtensionValidator



class EventNotificationsForm(forms.ModelForm):

    class Meta:
        model = EventNotifications
        fields = (
            'date_received',
            'filepath',
            'filename',
            'comment')
        labels = {
            'date_received': 'Date received',
            'filepath': 'File path',
            'filename' : 'Filename',
            'comment' : 'Comment',
        }