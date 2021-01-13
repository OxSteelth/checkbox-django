from django import forms
from .models import *

class ContactForm(forms.Form):
    name = forms.CharField(required=True, label='Your full name', widget=forms.TextInput(attrs={'placeholder': "Donald Duck"}))
    from_email = forms.EmailField(required=True, label='Your email', widget=forms.EmailInput(attrs={'placeholder': "donaldtheduck@company.co.nz"}))
    address = forms.CharField(required=True, label='Your address', widget=forms.TextInput(attrs={'id':"autocomplete",'placeholder': "Starting typing your address...",'onFocus':"geolocate()", 'type':"text"}))
    message = forms.CharField(widget=forms.Textarea(attrs={'placeholder': "Enter your message"}), required=False)
