from django import forms
from .models import *

class ContactForm(forms.Form):
    name = forms.CharField(required=True, label='Your full name')
    from_email = forms.EmailField(required=True, label='Your email')
    address = forms.CharField(required=True, label='Your address', widget=forms.TextInput(attrs={'id':"autocomplete",'placeholder': "Enter your address",'onFocus':"geolocate()", 'type':"text"}))
    message = forms.CharField(widget=forms.Textarea, required=False)
