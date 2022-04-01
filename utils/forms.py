from django import forms
from .models import *

class ActiveForm(forms.Form):
    active = forms.BooleanField(required=False)