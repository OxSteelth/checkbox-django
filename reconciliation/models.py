from django.db import models
from utils.choices import POC_CODES, LOSS_CATEGORY, RECONCILIATION_TYPE, NETWORK_CODES

# Create your models here.

class ReconciliationNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Reconciliation notifications"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename


class HHRVols(models.Model):
    poc = models.CharField(max_length=7, choices=POC_CODES, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    rec_type = models.CharField(max_length=2, choices=RECONCILIATION_TYPE, default='GN', verbose_name="Reconciliation type")
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    profiles = models.CharField(max_length=3, default='HHR', verbose_name="Profiles")
    loss_category_code = models.CharField(max_length=7, choices=LOSS_CATEGORY, verbose_name="Loss Category Code")
    flow_direction = models.CharField(max_length=1, choices=[('X', 'Load (exit)'), ('I', 'Injection')], verbose_name="Flow Direction")
    dedicated_nsp = models.CharField(max_length=1, choices=[('Y', 'Yes'), ('N', 'No')], verbose_name="Dedicated NSP")
    date = models.DateField()

    class Meta:
        verbose_name_plural = "HHR Submission [AV-090]"
        unique_together = (("poc", "network","rec_type","rec_participant","profiles",
        "loss_category_code","flow_direction","dedicated_nsp","date"),)

    def __str__(self):
        return self.poc

def append_to_class(class_name):
    for i in range(1,51):
        class_name.add_to_class('tp_quantity_%s' % i, models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True))

    class_name.add_to_class('checksum', models.DecimalField(max_digits=14, decimal_places=2))

append_to_class(HHRVols)


class ICPDays(models.Model):
    poc = models.CharField(max_length=7, choices=POC_CODES, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    metering_type = models.CharField(max_length=3, choices=[('HHR','HHR Half-hour'), ('NHH','NHH Non half-hour')], default='HHR', verbose_name="Metering Type")
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    active_icp_days = models.DecimalField(max_digits=8, decimal_places=0, verbose_name="Active ICP days")

    class Meta:
        verbose_name_plural = "ICP Days [AV-110]"
        unique_together = (("poc", "network","consumption_period","metering_type","rec_participant"),)

    def __str__(self):
        return self.poc


class Billed(models.Model):
    poc = models.CharField(max_length=7, choices=POC_CODES, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    actual_sales_kwh = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Actual Sales kWh")

    class Meta:
        verbose_name_plural = "Electricity Supplied Data [AV-120]"
        unique_together = (("poc", "network","consumption_period","rec_participant"),)

    def __str__(self):
        return self.poc


class HHRAggr(models.Model):    # Set ICP as foreign key to Customer model
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    icp_identifier = models.CharField(max_length=15, verbose_name="ICP identifier")
    poc = models.CharField(max_length=7, choices=POC_CODES, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    flow_direction = models.CharField(max_length=1, choices=[('X', 'Load (exit)'), ('I', 'Injection')], verbose_name="Flow Direction")
    monthly_qty_kwh = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Actual Sales kWh")

    class Meta:
        verbose_name_plural = "Monthly HHR ICP Aggregates [AV-140]"
        unique_together = (("rec_participant","consumption_period", "icp_identifier","poc",
        "network","flow_direction"),)

    def __str__(self):
        return "{}".format(self.icp_identifier)