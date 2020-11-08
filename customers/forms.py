from django import forms
from .models import *
from django.core.validators import FileExtensionValidator

class DateInput(forms.DateInput):
    input_type = 'date'

class NotificationsForm(forms.ModelForm):

    class Meta:
        model = Notifications
        fields = (
            'filename',
            'category',
            'date_added',
            'message',)
        labels = {
            'filename': 'Filename',
            'category': 'Category',
            'date_added' : 'Date added',
            'message' : 'Message',
        }
        widgets = {
            'date_added' : DateInput()
        }