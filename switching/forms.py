from django import forms
from .models import NTSwitch, ANSwitch, NWSwitch, AWSwitch, ACSwitch
from .models import SwitchNotifications
from .models import RegistryNotifications

class DateInput(forms.DateInput):
    input_type = "date"

class CommentBox(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

class RegistryNotificationsForm(forms.ModelForm):

    class Meta:
        model = RegistryNotifications
        fields = (
            'date_received',
            'filepath',
            'filename',
            'comment')
        labels = {
            'date_received': 'Date received',
            'filepath': 'File path',
            'filename' : 'Filename',
            'comment' : 'Comment',
        }

class SwitchNotificationsForm(forms.ModelForm):

    class Meta:
        model = SwitchNotifications
        fields = (
            'switch_type',
            'breach_type',
            'defaulting_participant',
            'other_participant',
            'icp_identifier',
            'sent_date',
            'due_date',
            'days_due',
            'days_overdue',
            )
        labels = {
            'switch_type': 'Switch type',
            'breach_type' : 'Breach type',
            'defaulting_participant' : 'Defaulting Participant',
            'other_participant' : 'Other Participant',
            'icp_identifier' : 'ICP ID',
            'sent_date' : 'Sent Date',
            'due_date' : 'Due Date',
            'days_due' : 'Days Due',
            'days_overdue' : 'Days Overdue'
        }
        widgets = {
            'sent_date' : DateInput(),
            'due_date' : DateInput(),
        }


class NTSwitchForm(forms.ModelForm):

    class Meta:
        model = NTSwitch
        fields = (
            'icp_identifier',
            'address_unit',
            'address_number',
            'address_street',
            'address_suburb',
            'address_town',
            'address_postcode',
            'address_region',
            'property_name',
            'transfer_date',
            'switch_type',
            'proposed_profiles',
            'proposed_anzsic',
            'user_reference')
        labels = {
            'icp_identifier': 'ICP identifier',
            'address_unit': 'Address Unit',
            'address_number' : 'Address Number',
            'address_street' : 'Address Street',
            'address_suburb' : 'Address Suburb',
            'address_town' : 'Address Town',
            'address_postcode': 'Address Postcode',
            'address_region' : 'Address region',
            'property_name' : 'Property name',
            'transfer_date' : 'Proposed transfer date',
            'switch_type' : 'Switch type',
            'proposed_profiles' : 'Proposed profiles',
            'proposed_anzsic' : 'ANZSIC',
            'user_reference' : 'User reference'
        }
        widgets = {
            'transfer_date' : DateInput()
        }

class ANSwitchForm(forms.ModelForm):

    class Meta:
        model = ANSwitch
        fields = (
            'icp_identifier',
            'response_code',
            'transfer_date',
            'user_reference')
        labels = {
            'icp_identifier': 'ICP identifier',
            'response_code': 'Response code',
            'transfer_date' : 'Expected transfer date',
            'user_reference' : 'User reference',
        }
        widgets = {
            'transfer_date' : DateInput()
        }

class NWSwitchForm(forms.ModelForm):

    class Meta:
        model = NWSwitch
        fields = (
            'icp_identifier',
            'withdrawal_advisory_code',
            'user_reference')
        labels = {
            'icp_identifier': 'ICP identifier',
            'withdrawal_advisory_code': 'Withdrawal Advisory Code',
            'user_reference' : 'User reference',
        }

class AWSwitchForm(forms.ModelForm):

    class Meta:
        model = AWSwitch
        fields = (
            'icp_identifier',
            'withdrawal_transfer_status',
            'user_reference')
        labels = {
            'icp_identifier': 'ICP identifier',
            'withdrawal_transfer_status': 'Withdrawal Transfer Status',
            'user_reference' : 'User reference',
        }

class ACSwitchForm(forms.ModelForm):

    class Meta:
        model = ACSwitch
        fields = (
            'icp_identifier',
            'actual_transfer_date',
            'switch_read_ack',
            'user_reference')
        labels = {
            'icp_identifier': 'ICP identifier',
            'actual_transfer_date': 'Actual transfer date',
            'switch_read_ack' : 'Switch read acknowledgement',
            'user_reference' : 'User reference',
        }
        widgets = {
            'actual_transfer_date' : DateInput(),
        }
