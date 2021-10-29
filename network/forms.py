from django import forms
from .models import *
from utils.inputs.choices import *
import datetime, calendar

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]


class HeaderRecordForm(forms.ModelForm):

    class Meta:
        model = HeaderRecord
        fields = (
            'file_type',
            'eiep_version',
            'file_status',
            )
        labels = {
            'file_type': 'File type',
            'eiep_version': 'EIEP version',
            'file_status': 'File status',
        }

class NetworkNotificationsForm(forms.ModelForm):

    class Meta:
        model = NetworkNotifications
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
    recipient_participant = forms.ChoiceField(choices=NETWORK_CODES)
    billing_month = forms.ChoiceField(choices=MONTH_CHOICES, initial=(datetime.datetime.today() + pd.DateOffset(months=-1)).month)
    billing_year = forms.ChoiceField(choices=YEAR_CHOICES, initial=(datetime.datetime.today() + pd.DateOffset(months=-1)).year)
    file_status = forms.ChoiceField(choices=FILE_STATUS, initial='R')