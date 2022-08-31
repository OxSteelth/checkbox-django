from django.db import models
from utils.inputs.choices import *
from utils.models import *

class RegistryNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Reports / Registry"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename


class SwitchNotifications(models.Model):

    record_type = models.CharField(max_length=3)
    switch_type = models.CharField(max_length=2, choices=NT_RESPONSE_CHOICES, verbose_name="Switch type")
    breach_type = models.CharField(max_length=2, choices=SWITCH_BREACH_TYPES, verbose_name="Breach type")
    defaulting_participant = models.CharField(max_length=4, verbose_name="Defaulting Participant ID")
    other_participant = models.CharField(max_length=4, verbose_name="Non-Defaulting Participant ID")
    icp_identifier = models.CharField(max_length=15, verbose_name="ICP identifier")
    sent_date = models.DateField(verbose_name="Sent date")
    due_date = models.DateField(verbose_name="Due date")
    days_due = models.DecimalField(max_digits=5, decimal_places=0, verbose_name="Days till due")
    days_overdue = models.DecimalField(max_digits=5, decimal_places=0, blank=True, null=True, verbose_name="Days overdue")

    class Meta:
        verbose_name_plural = "Reports / Switch Breach Compliance Report, PR-040"
        unique_together = (("switch_type", "breach_type", "icp_identifier", "defaulting_participant"),)

    def __str__(self):
        return self.icp_identifier


class NTSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)

    address_unit = models.CharField(max_length=20, blank=True)
    address_number = models.CharField(max_length=25, blank=True)
    address_street = models.CharField(max_length=30, blank=True)
    address_suburb = models.CharField(max_length=30, blank=True)
    address_town = models.CharField(max_length=30, blank=True)
    address_postcode = models.DecimalField(max_digits=4, decimal_places=0, blank=True, null=True)
    address_region = models.CharField(max_length=20, choices=REGION_CHOICES, blank=True)
    property_name = models.CharField(max_length=75, blank=True)
    
    transfer_date = models.DateField()
    switch_type = models.CharField(max_length=30, choices=NT_RESPONSE_CHOICES, default="TR")
    proposed_profiles = models.CharField(max_length=25, default="HHR")
    
    proposed_anzsic = models.ForeignKey(ANZSICCodes, on_delete=models.PROTECT, null=True, blank=True)
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Requests / Make Switch Request NT, RS-010"

    def __str__(self):
        return self.icp_identifier

class ANSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    response_code = models.CharField(max_length=2, choices=AN_RESPONSE_CHOICES)
    transfer_date = models.DateField()
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Requests / Acknowledge Switch Request AN, RS-020"

    def __str__(self):
        return self.icp_identifier

class CSSwitchInstallation(models.Model):
    
    icp_identifier = models.CharField(max_length=15)
    transfer_date = models.DateField()
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    meter_installation_id = models.DecimalField(max_digits=3, decimal_places=0)
    average_daily_consumption = models.DecimalField(max_digits=6, decimal_places=0)
    key_held_indicator = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')])

    class Meta:
        verbose_name_plural = "Requests / Complete Switch CS, RS-050 (Installations)"
        unique_together = (("icp_identifier", "meter_installation_id"),)

    def __str__(self):
        return str(self.icp_identifier) + ',' + str(self.meter_installation_id)

class CSSwitchComponent(models.Model):
    
    meter_installation_id = models.ForeignKey(CSSwitchInstallation, on_delete=models.CASCADE)

    meter_serial_id = models.CharField(max_length=25)
    last_read_date = models.DateField()
    meter_reader_notes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Requests / Complete Switch CS, RS-050 (Components)"
        unique_together = (("meter_installation_id", "meter_serial_id"),)

    def __str__(self):
        return str(self.meter_serial_id)


class CSSwitchChannels(models.Model):
    
    meter_serial_id = models.ForeignKey(CSSwitchComponent, on_delete=models.CASCADE)

    channel_number = models.DecimalField(max_digits=2, decimal_places=0)
    reading = models.DecimalField(max_digits=12, decimal_places=0)
    actual_estimate = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate')])

    class Meta:
        verbose_name_plural = "Requests / Complete Switch CS, RS-050 (Channels)"
        unique_together = (("meter_serial_id", "channel_number"),)

    def __str__(self):
        return str(self.channel_number)


class RRSwitchInstallation(models.Model):
    
    icp_identifier = models.CharField(max_length=15)
    transfer_date = models.DateField()
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    meter_installation_id = models.DecimalField(max_digits=3, decimal_places=0)

    class Meta:
        verbose_name_plural = "Requests / Replace Switch Reading RR, RS-050 (Installations)"
        unique_together = (("icp_identifier", "meter_installation_id"),)

    def __str__(self):
        return str(self.icp_identifier) + ',' + str(self.meter_installation_id)


class RRSwitchComponent(models.Model):
    
    meter_installation_id = models.ForeignKey(RRSwitchInstallation, on_delete=models.CASCADE)

    meter_serial_id = models.CharField(max_length=25)

    class Meta:
        verbose_name_plural = "Requests / Replace Switch Reading RR, RS-050 (Components)"
        unique_together = (("meter_installation_id", "meter_serial_id"),)

    def __str__(self):
        return str(self.meter_serial_id)


class RRSwitchChannels(models.Model):
    
    meter_serial_id = models.ForeignKey(RRSwitchComponent, on_delete=models.CASCADE)

    channel_number = models.DecimalField(max_digits=2, decimal_places=0)
    reading = models.DecimalField(max_digits=12, decimal_places=0)
    actual_estimate = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate')])

    class Meta:
        verbose_name_plural = "Requests / Replace Switch Reading RR, RS-050 (Channels)"
        unique_together = (("meter_serial_id", "channel_number"),)

    def __str__(self):
        return str(self.channel_number)


class NWSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    withdrawal_advisory_code = models.CharField(max_length=15, choices=NW_RESPONSE_CHOICES)
    user_reference = models.CharField(max_length=32, blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Requests / Make Withdrawal Request NW, RW-010"

    def __str__(self):
        return self.icp_identifier

class AWSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    withdrawal_transfer_status = models.CharField(max_length=15, choices=[('A', 'Withdrawal accepted'), ('R', 'Withdrawal rejected')])
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Requests / Acknowledge Withdrawal Request AW, RW-020"

    def __str__(self):
        return self.icp_identifier

class ACSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    actual_transfer_date = models.DateField()
    switch_read_ack = models.CharField(max_length=15, choices=[('A', 'Change accepted'), ('R', 'Change rejected')])
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Requests / Acknowledge Switch Read Change AC, RC-020"

    def __str__(self):
        return self.icp_identifier

