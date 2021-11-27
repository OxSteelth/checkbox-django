from django import forms
from .models import *
import datetime, calendar
from dateutil.relativedelta import relativedelta

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

current_month = datetime.datetime.now().replace(day=1).date()
r_0 = current_month - relativedelta(months=1)
# Initial R0; Revision files R1, R3, R7, R14
CONSUMPTION_MONTH_CHOICES = [(r_0, 'R0, ' + r_0.strftime("%m/%Y"))]     # R0
for r in [1,3,7,14]:
    r_month = current_month.replace(day=1) - relativedelta(months = r + 1)
    CONSUMPTION_MONTH_CHOICES.append((r_month, 'R' + str(r) + ', '+ r_month.strftime("%m/%Y")))
print(CONSUMPTION_MONTH_CHOICES)

class BillingForm(forms.Form):
    consumption_month = forms.ChoiceField(choices=CONSUMPTION_MONTH_CHOICES)
    
class HeaderForm(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')