from django import forms
from .models import *
from utils.inputs.choices import *
from reconciliation.forms import CONSUMPTION_MONTH_CHOICES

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
    recipient_participant = forms.ChoiceField(choices=NETWORK_CODES, initial='VECT')
    consumption_month = forms.ChoiceField(choices=CONSUMPTION_MONTH_CHOICES)
    file_status = forms.ChoiceField(choices=FILE_STATUS, initial='I')