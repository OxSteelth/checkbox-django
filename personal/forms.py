from django import forms
from .models import *
from django.utils.safestring import mark_safe
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Field, Div, ButtonHolder, Submit, Hidden
from crispy_forms.bootstrap import FormActions
from django.core.validators import EMPTY_VALUES

class DateInput(forms.DateInput):
    input_type = "date"

class ContactForm(forms.Form):
    firstname = forms.CharField(required=True, label='Your first name', widget=forms.TextInput(attrs={'placeholder': "Joe"}))
    lastname = forms.CharField(required=True, label='Your last name', widget=forms.TextInput(attrs={'placeholder': "Bloggs"}))
    email = forms.EmailField(required=True, label='Your email', widget=forms.EmailInput(attrs={'placeholder': "joe@company.co.nz"}))
    address = forms.CharField(required=False, label='Your address', widget=forms.TextInput(attrs={'id':"autocomplete",'placeholder': "Starting typing your address...",'onFocus':"geolocate()", 'type':"text"}))
    message = forms.CharField(widget=forms.Textarea(attrs={'placeholder': "Enter your message"}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper(self)
        self.helper.form_tag = False
        self.helper.disable_csrf = True

        self.helper.layout = Layout(
            Div(
                Div('firstname',css_class='col-md-6',),
                Div('lastname',css_class='col-md-6',),
                css_class='row',
            ),
            'email',
            'address',
            'message',
        )


class JoinForm(forms.Form):

    address = forms.CharField(required=True, label=False, widget=forms.TextInput(attrs={'id':"autocomplete",'placeholder': "Starting by typing your address...",'onFocus':"geolocate()", 'type':"text"}))

    street_number = forms.CharField(required=False, label='Street Number', widget=forms.TextInput(attrs={'id':"street_number",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    street_name = forms.CharField(required=False, label='Street Name', widget=forms.TextInput(attrs={'id':"route",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    suburb = forms.CharField(required=False, label='Suburb', widget=forms.TextInput(attrs={'id':"sublocality_level_1",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    city = forms.CharField(required=False, label='City', widget=forms.TextInput(attrs={'id':"administrative_area_level_1",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))
    region = forms.CharField(required=False, label='Region', widget=forms.TextInput(attrs={'id':"locality",'placeholder': "Automatic field", 'disabled':"true", 'type':"hidden"}))


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper(self)
        self.helper.form_tag = False
        self.helper.disable_csrf = True


        self.helper.layout = Layout(
            'address',
            'street_number',
            'street_name',
            'suburb',
            'city',
            'region',
        )


class NewCustomerSignUpForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper(self)

        self.helper.form_tag = False
        self.helper.disable_csrf = True

        self.helper.layout = Layout(
                Div(
                    Div('firstname',css_class='col-md-6',),
                    Div('lastname',css_class='col-md-6',),
                    css_class='row',
                ),
                'email',
                'phone',
                Div('icp_identifier', css_class="hiddenformfield"),
                Div('address', css_class="hiddenformfield"),
                Div('proposed_plan', css_class="hiddenformfield"),
                'company',
                'nzbn',
                # 'industry',
                'new_connection',
                'medically_dependent',
                'vulnerable_customer',
                Field('switch_type', id="id_switch_type"),
                Div('proposed_transfer_date', id="id_proposed_transfer_date"),
                Div('previous_address', id="id_previous_address"),
                'source',
            )
        self.fields['vulnerable_customer'].help_text = "* Vulnerable means relying on mains electricity because of age, health, or disability [a power cut may threaten health or wellbeing]"

    def clean(self):
        switchtype = self.cleaned_data.get('switch_type', False)
        if switchtype=='MI':
            # validate the move in date
            moveindate = self.cleaned_data.get('proposed_transfer_date', None)
            if moveindate in EMPTY_VALUES:
                self._errors['proposed_transfer_date'] = self.error_class([
                    'A date is required'])
        return self.cleaned_data

    class Meta:
        model = NewCustomerSignUp
        fields = (
            # pre populated
            'firstname',
            'lastname',
            'email',
            'phone',
            'icp_identifier',
            'address',
            'proposed_plan',
            # second stage form - new information
            'company',
            'nzbn',
            'industry',
            'new_connection',
            'medically_dependent',
            'vulnerable_customer',
            # Switch type
            'switch_type',
            'proposed_transfer_date',
            'previous_address',
            'source',
            )
        labels = {
            # pre populated
            'firstname': 'Your first name',
            'lastname': 'Your last name',
            'phone' : 'Your phone number (mobile preferred)',
            'email': 'Your email',
            'icp_identifier': 'ICP identifier',
            'address': 'Your Physical Address',
            'proposed_plan': 'Proposed retail plan',
            # second stage form - new information
            'company': 'Your business name (if applicable)',
            'nzbn': 'Your NZBN (if known)',
            'industry': 'What is your premises being used for?',
            'new_connection': 'Is this the first time electricity is being connected at this property (e.g., because the building is new)?',
            'medically_dependent': 'Does anyone in your premises require power for critical medical equipment?',
            'vulnerable_customer': "Is anyone on your premises vulnerable?",
            # switch type
            'switch_type': 'Please choose the one that best describes your situation',
            'proposed_transfer_date': "If moving, please provide your move in date",
            'previous_address': 'If moving, please provide your previous address',
            'source': '(Optional) How did you hear about us?'
        }
        widgets = {
            'proposed_transfer_date': DateInput(),
            'previous_address': forms.TextInput(attrs={'name':"previous_address", 'id':"autocomplete",'placeholder': "Starting by typing your address...",'onFocus':"geolocate()", 'type':"text"})
        }



class SelectPropertyForm(forms.Form):
    property_name = forms.ChoiceField(label=False)
    icp_identifier = forms.CharField(required=False, label=False, widget=forms.TextInput(attrs={'placeholder': "Enter your ICP no."}))

    def __init__(self, propertyList, *args, **kwargs):
        self.propertyList = propertyList
        super(SelectPropertyForm,self).__init__(*args,**kwargs)
        self.fields['property_name'].widget = forms.RadioSelect(attrs={'checked': "checked"})
        self.fields['property_name'].choices = self.propertyList
