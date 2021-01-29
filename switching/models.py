from django.db import models
from utils.inputs.choices import *


class RegistryNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Notifications | Registry"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename


class SwitchNotifications(models.Model):

    switch_type = models.CharField(max_length=2, choices=SWITCHTYPES)
    timestamp = models.DateTimeField()
    filename = models.CharField(max_length=50)
    icp_identifier = models.CharField(max_length=15)
    comment = models.TextField(blank=True, null=True)
    
    nt_switch = models.DateTimeField(blank=True, null=True)
    an_switch = models.DateTimeField(blank=True, null=True)
    cs_switch = models.DateTimeField(blank=True, null=True)
    rr_switch = models.DateTimeField(blank=True, null=True)
    nw_switch = models.DateTimeField(blank=True, null=True)
    aw_switch = models.DateTimeField(blank=True, null=True)
    ac_switch = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Notifications | Switching"
        unique_together = (("switch_type", "timestamp", "filename","icp_identifier"),)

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
    
    proposed_anzsic = models.CharField(max_length=7, choices=ANZSIC_TYPE_CHOICES, blank=True, default='000000')
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Make Switch Request NT | RS-010"

    def __str__(self):
        return self.icp_identifier

class ANSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    response_code = models.CharField(max_length=2, choices=AN_RESPONSE_CHOICES)
    transfer_date = models.DateField()
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Acknowledge Switch Request AN | RS-020"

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
        verbose_name_plural = "Complete Switch CS | RS-050 | Meter Installations"
        unique_together = (("icp_identifier", "meter_installation_id"),)

    def __str__(self):
        return self.icp_identifier

class CSSwitchComponent(models.Model):
    
    meter_installation_id = models.ForeignKey(CSSwitchInstallation, on_delete=models.CASCADE)

    meter_serial_id = models.CharField(max_length=25)
    last_read_date = models.DateField()
    meter_reader_notes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Complete Switch CS | RS-050 | Meter Components"

    def __str__(self):
        return self.meter_serial_id


class CSSwitchChannels(models.Model):
    
    meter_serial_id = models.ForeignKey(CSSwitchComponent, on_delete=models.CASCADE)

    channel_number = models.DecimalField(max_digits=2, decimal_places=0)
    reading = models.DecimalField(max_digits=12, decimal_places=0)
    actual_estimate = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate')])

    class Meta:
        verbose_name_plural = "Complete Switch CS | RS-050 | Meter Channels"

    def __str__(self):
        return self.channel_number


class RRSwitch(models.Model):
    
    icp_identifier = models.CharField(max_length=15)
    transfer_date = models.DateField()
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    meter_installation_id = models.DecimalField(max_digits=3, decimal_places=0)
    meter_serial_id = models.CharField(max_length=25)
    channel_number = models.DecimalField(max_digits=2, decimal_places=0)
    reading = models.DecimalField(max_digits=12, decimal_places=0)
    actual_estimate = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate')])

    class Meta:
        verbose_name_plural = "Replace Switch Reading RR | RS-050"

    def __str__(self):
        return self.icp_identifier


class RRSwitchInstallation(models.Model):
    
    icp_identifier = models.CharField(max_length=15)
    transfer_date = models.DateField()
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    meter_installation_id = models.DecimalField(max_digits=3, decimal_places=0)

    class Meta:
        verbose_name_plural = "Replace Switch Reading RR | RS-050 | Meter Installations"
        unique_together = (("icp_identifier", "meter_installation_id"),)

    def __str__(self):
        return self.icp_identifier


class RRSwitchComponent(models.Model):
    
    meter_installation_id = models.ForeignKey(RRSwitchInstallation, on_delete=models.CASCADE)

    meter_serial_id = models.CharField(max_length=25)

    class Meta:
        verbose_name_plural = "Replace Switch Reading RR | RS-050 | Meter Components"

    def __str__(self):
        return self.meter_serial_id


class RRSwitchChannels(models.Model):
    
    meter_serial_id = models.ForeignKey(RRSwitchComponent, on_delete=models.CASCADE)

    channel_number = models.DecimalField(max_digits=2, decimal_places=0)
    reading = models.DecimalField(max_digits=12, decimal_places=0)
    actual_estimate = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate')])

    class Meta:
        verbose_name_plural = "Replace Switch Reading RR | RS-050 | Meter Channels"

    def __str__(self):
        return self.channel_number


class NWSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    withdrawal_advisory_code = models.CharField(max_length=15, choices=NW_RESPONSE_CHOICES)
    user_reference = models.CharField(max_length=32, blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Make Withdrawal Request NW | RW-010"

    def __str__(self):
        return self.icp_identifier

class AWSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    withdrawal_transfer_status = models.CharField(max_length=15, choices=[('A', 'Withdrawal accepted'), ('R', 'Withdrawal rejected')])
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Acknowledge Withdrawal Request AW | RW-020"

    def __str__(self):
        return self.icp_identifier

class ACSwitch(models.Model):

    icp_identifier = models.CharField(max_length=15, unique=True)
    actual_transfer_date = models.DateField()
    switch_read_ack = models.CharField(max_length=15, choices=[('A', 'Change accepted'), ('R', 'Change rejected')])
    user_reference = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Acknowledge Switch Read Change AC | RC-020"

    def __str__(self):
        return self.icp_identifier

