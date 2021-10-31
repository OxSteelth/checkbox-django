from django import forms
from .models import *
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
import datetime, calendar
from utils.inputs import choices

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class YearMonthForm(forms.Form):

    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)
