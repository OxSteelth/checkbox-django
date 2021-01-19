from django import forms
from .models import *

class ContactForm(forms.Form):
    name = forms.CharField(required=True, label='Your full name', widget=forms.TextInput(attrs={'placeholder': "Donald Duck"}))
    from_email = forms.EmailField(required=True, label='Your email', widget=forms.EmailInput(attrs={'placeholder': "donaldtheduck@company.co.nz"}))
    address = forms.CharField(required=True, label='Your address', widget=forms.TextInput(attrs={'id':"autocomplete",'placeholder': "Starting typing your address...",'onFocus':"geolocate()", 'type':"text"}))
    message = forms.CharField(widget=forms.Textarea(attrs={'placeholder': "Enter your message"}), required=False)


class JoinForm(forms.Form):
    name = forms.CharField(required=True, label='Your full name', widget=forms.TextInput(attrs={'placeholder': "Donald Duck"}))
    from_email = forms.EmailField(required=True, label='Your email', widget=forms.EmailInput(attrs={'placeholder': "donaldtheduck@company.co.nz"}))
    address = forms.CharField(required=True, label='Your address', widget=forms.TextInput(attrs={'id':"autocomplete",'placeholder': "Starting typing your address...",'onFocus':"geolocate()", 'type':"text"}))

    street_number = forms.CharField(required=True, label='Street Number', widget=forms.TextInput(attrs={'id':"street_number",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    street_name = forms.CharField(required=True, label='Street Name', widget=forms.TextInput(attrs={'id':"route",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    suburb = forms.CharField(required=False, label='Suburb', widget=forms.TextInput(attrs={'id':"sublocality_level_1",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    city = forms.CharField(required=False, label='City', widget=forms.TextInput(attrs={'id':"locality",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))


class SelectPropertyForm(forms.Form):
    property_name = forms.ChoiceField()

    def __init__(self, propertyList, *args, **kwargs):
        self.propertyList = propertyList
        super(SelectPropertyForm,self).__init__(*args,**kwargs)
        self.fields['property_name'].widget = forms.RadioSelect()
        self.fields['property_name'].choices = self.propertyList
