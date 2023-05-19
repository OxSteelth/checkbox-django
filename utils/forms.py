from django import forms
from .models import *

class ActiveForm(forms.Form):
    published = forms.BooleanField(required=False)