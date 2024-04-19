from django import forms
from customers.forms import month_choices_all
from .models import *
import datetime
from dateutil.relativedelta import relativedelta

def month_choices_revisions():
    current_month = datetime.datetime.now().replace(day=1).date()
    r_0 = current_month - relativedelta(months=1)
    # Initial R0; Revision files R1, R3, R7, R14
    CONSUMPTION_MONTH_CHOICES = [(current_month, 'Current Month, ' + current_month.strftime("%m/%Y"))]     # For R0
    CONSUMPTION_MONTH_CHOICES.append((r_0, 'R0, ' + r_0.strftime("%m/%Y")))
    # For R1, R3, R7 & R14
    for r in [1,3,7,14]:
        r_month = current_month.replace(day=1) - relativedelta(months = r)
        CONSUMPTION_MONTH_CHOICES.append((r_month, 'R' + str(r) + ', '+ r_month.strftime("%m/%Y")))

    return CONSUMPTION_MONTH_CHOICES

class BillingFormReconciliation(forms.Form):
    consumption_month = forms.ChoiceField(choices=month_choices_all)
    
class HeaderForm(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')