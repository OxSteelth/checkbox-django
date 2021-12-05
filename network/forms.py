from django import forms
from .models import *
from utils.inputs.choices import *
import datetime, calendar
from dateutil.relativedelta import relativedelta

current_month = datetime.datetime.now().replace(day=1).date()
r_0 = current_month - relativedelta(months=1)
# Initial R0; Revision files R1, R3, R7, R14
CONSUMPTION_MONTH_CHOICES = [(current_month, 'Current Month, ' + current_month.strftime("%m/%Y"))]     # R0
CONSUMPTION_MONTH_CHOICES.append((r_0, 'R0, ' + r_0.strftime("%m/%Y")))
for r in [1,3,7,14]:
    r_month = current_month.replace(day=1) - relativedelta(months = r + 1)
    CONSUMPTION_MONTH_CHOICES.append((r_month, 'R' + str(r) + ', '+ r_month.strftime("%m/%Y")))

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
    consumption_month = forms.ChoiceField(choices=CONSUMPTION_MONTH_CHOICES)
    file_status = forms.ChoiceField(choices=FILE_STATUS, initial='I')