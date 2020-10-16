from django import forms
from .models import *

class HeaderForm(forms.ModelForm):

    class Meta:
        model = HeaderRecord
        fields = (
            'file_type',
            'eiep_version',
            'recipient_participant',
            'report_month',
            'file_status',
            )
        labels = {
            'file_type': 'File type',
            'eiep_version': 'EIEP version',
            'recipient_participant': 'Network recipient',
            'report_month': 'Report month',
            'file_status': 'File status',
        }
