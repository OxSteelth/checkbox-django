from django import forms
from .models import *
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
import datetime, calendar
from utils.inputs import choices
from dateutil.relativedelta import relativedelta

def month_choices_all():

    current_month = datetime.datetime.now().replace(day=1).date()
    r_0 = current_month - relativedelta(months=1)
    # Initial R0; Revision files R1, R3, R7, R14
    CONSUMPTION_MONTH_CHOICES = [(current_month, 'Current Month, ' + current_month.strftime("%m/%Y"))]
    CONSUMPTION_MONTH_CHOICES.append((r_0, 'R0, ' + r_0.strftime("%m/%Y")))     # R0
    for r in range(1,13):
        r_month = current_month.replace(day=1) - relativedelta(months = r)
        CONSUMPTION_MONTH_CHOICES.append((r_month, 'R' + str(r) + ', '+ r_month.strftime("%m/%Y")))
    
    return CONSUMPTION_MONTH_CHOICES

class BillingFormCustomers(forms.Form):
    consumption_month = forms.ChoiceField(choices=month_choices_all)