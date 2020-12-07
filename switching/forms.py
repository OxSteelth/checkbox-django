from django import forms
from .models import NTSwitch, ANSwitch, NWSwitch, AWSwitch, ACSwitch, CSSwitch, RRSwitch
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
            'timestamp',
            'filename',
            'icp_identifier',
            'comment')
        labels = {
            'switch_type': 'Switch type',
            'timestamp': 'Timestamp',
            'filename' : 'Filename',
            'icp_identifier' : 'ICP',
            'comment' : 'Comment',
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

class CSSwitchForm(forms.ModelForm):

    class Meta:
        model = CSSwitch
        fields = (
            'icp_identifier',
            'transfer_date',
            'user_reference',
            'meter_installation_id',
            'average_daily_consumption',
            'key_held_indicator',
            'meter_serial_id',
            'last_read_date',
            'meter_reader_notes',
            'channel_number',
            'reading',
            'actual_estimate',
            )
        labels = {
            'icp_identifier': 'ICP identifier',
            'transfer_date': 'Actual transfer date',
            'user_reference' : 'Premises notes',
            'meter_installation_id' : 'Meter installation ID',
            'average_daily_consumption': 'Average daily consumption',
            'key_held_indicator': 'Key held indicator',
            'meter_serial_id' : 'Meter component serial number',
            'last_read_date' : 'Last read date',
            'meter_reader_notes': 'Meter reader notes',
            'channel_number': 'Channel number',
            'reading' : 'Reading',
            'actual_estimate' : 'Actual or estimate',
        }
        widgets = {
            'transfer_date' : DateInput(),
            'last_read_date' : DateInput()
        }

class RRSwitchForm(forms.ModelForm):

    class Meta:
        model = RRSwitch
        fields = (
            'icp_identifier',
            'transfer_date',
            'user_reference',
            'meter_installation_id',
            'meter_serial_id',
            'channel_number',
            'reading',
            'actual_estimate',
            )
        labels = {
            'icp_identifier': 'ICP identifier',
            'transfer_date': 'Actual transfer date',
            'user_reference' : 'Premises notes',
            'meter_installation_id' : 'Meter installation ID',
            'meter_serial_id' : 'Meter component serial number',
            'channel_number': 'Channel number',
            'reading' : 'Reading',
            'actual_estimate' : 'Actual or estimate',
        }
        widgets = {
            'transfer_date' : DateInput(),
        }