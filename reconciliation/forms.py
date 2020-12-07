from django import forms
from .models import *
import datetime, calendar

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class HeaderForm(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

class ReconciliationNotificationsForm(forms.ModelForm):

    class Meta:
        model = ReconciliationNotifications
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


class BillingForm(forms.Form):
    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)