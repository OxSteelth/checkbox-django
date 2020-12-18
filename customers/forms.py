from django import forms
from .models import *
from django.core.validators import FileExtensionValidator
import datetime, calendar

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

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


class CustomersForm(forms.ModelForm):

    class Meta:
        model = Customers
        exclude = ['customer_no']
        widgets = {
        'start_date': forms.DateInput(format=('%d/%m/%Y'), attrs={'class':'form-control', 'placeholder':'Select a date', 'type':'date'}),
        }


class RaiseInvoicesForm(forms.Form):

    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)
