from django.db import models
from utils.inputs.choices import *
from utils.models import *

lcc = list(LossCategoryCodes.objects.filter(network__in=[i for (i,j) in NETWORK_CODES]).distinct().values_list('loss_category_code', flat=True))
LOSS_CATEGORY = [(x,y) for x,y in zip(lcc,lcc)]


# Create your models here.
class ReconciliationNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Reports / RM notifications"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename


class HHRVols(models.Model):
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    rec_type = models.CharField(max_length=2, choices=RECONCILIATION_TYPE, default='GN', verbose_name="Reconciliation type")
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    profiles = models.CharField(max_length=3, default='HHR', verbose_name="Profiles")
    loss_category_code = models.CharField(max_length=7, choices=LOSS_CATEGORY, verbose_name="Loss Category Code")
    flow_direction = models.CharField(max_length=1, choices=[('X', 'Load (exit)'), ('I', 'Injection')], verbose_name="Flow Direction")
    dedicated_nsp = models.CharField(max_length=1, choices=[('Y', 'Yes'), ('N', 'No')], verbose_name="Dedicated NSP")
    date = models.DateField()

    class Meta:
        verbose_name_plural = "Submission Files / HHR Volumes, AV-090"
        # unique_together = (("poc", "network","rec_type","rec_participant","profiles",
        # "loss_category_code","flow_direction","dedicated_nsp","date"),)

    def __str__(self):
        return self.poc

def append_to_class(class_name):
    for i in range(1,51):
        class_name.add_to_class('tp_quantity_%s' % i, models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True))

    class_name.add_to_class('checksum', models.DecimalField(max_digits=14, decimal_places=2))

append_to_class(HHRVols)


class ICPDays(models.Model):
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    metering_type = models.CharField(max_length=3, choices=[('HHR','HHR Half-hour'), ('NHH','NHH Non half-hour')], default='HHR', verbose_name="Metering Type")
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    active_icp_days = models.DecimalField(max_digits=8, decimal_places=0, verbose_name="Active ICP days")

    class Meta:
        verbose_name_plural = "Submission Files / ICP Days, AV-110"
        # unique_together = (("poc", "network","consumption_period","metering_type","rec_participant"),)

    def __str__(self):
        return self.poc


class Billed(models.Model):
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    actual_sales_kwh = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Actual Sales kWh")

    class Meta:
        verbose_name_plural = "Submission Files / Electricity Supplied Data, AV-120"
        # unique_together = (("poc", "network","consumption_period","rec_participant"),)

    def __str__(self):
        return self.poc


class HHRAggr(models.Model):    # Set ICP as foreign key to Customer model
    rec_participant = models.CharField(max_length=4, verbose_name="Reconciliation Participant")
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    icp_identifier = models.CharField(max_length=15, verbose_name="ICP ID")
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    flow_direction = models.CharField(max_length=1, choices=[('X', 'Load (exit)'), ('I', 'Injection')], verbose_name="Flow Direction")
    monthly_qty_kwh = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Actual Sales kWh")

    class Meta:
        verbose_name_plural = "Submission Files / Monthly HHR ICP Aggregates, AV-140"
        # unique_together = (("rec_participant","consumption_period", "icp_identifier","poc",
        # "network","flow_direction"),)

    def __str__(self):
        return "{}".format(self.icp_identifier)
    

class ICPMiss(models.Model):
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    revision_cycle = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Revision cycle")
    balancing_area = models.CharField(max_length=12, verbose_name="Balancing area")
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, verbose_name="Network Code")
    rec_participant = models.CharField(max_length=4, verbose_name="Participant ID")
    discrepancy_type = models.CharField(max_length=1, choices=[('R', 'ICP missing in Registry list'), ('A', 'ICP missing in monthly aggregates')], verbose_name="Discrepancy type")
    icp_identifier = models.CharField(max_length=15, verbose_name="ICP ID")

    class Meta:
        verbose_name_plural = "Reports / Missing HHR ICPs, GR-090"
        unique_together = (("consumption_period","revision_cycle","balancing_area","poc",
        "network","rec_participant","icp_identifier"),)
    
    def __str__(self):
        return "{}".format(self.icp_identifier)

class ICPMSum(models.Model):
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    revision_cycle = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Revision cycle")
    rec_participant = models.CharField(max_length=4, verbose_name="Participant ID")
    discrepancies = models.DecimalField(max_digits=8, decimal_places=0, blank=True, null=True, verbose_name="Number of discrepancies")

    class Meta:
        verbose_name_plural = "Reports / Missing HHR ICPs summary, GR-140"
        unique_together = (("consumption_period","revision_cycle","rec_participant"),)
    
    def __str__(self):
        return "{}".format(self.consumption_period)

class ICPComp(models.Model):
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    revision_cycle = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Revision cycle")
    balancing_area = models.CharField(max_length=12, verbose_name="Balancing area")
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, verbose_name="Network ID")
    rec_participant = models.CharField(max_length=4, verbose_name="Participant ID")
    submission_type = models.CharField(max_length=3, choices=[('HHR', 'HHR'), ('NHH', 'NHH')], verbose_name="Submission type")
    registry_icp_days = models.DecimalField(max_digits=9, decimal_places=0, blank=True, null=True, verbose_name="Registry ICP days")
    icp_days = models.DecimalField(max_digits=9, decimal_places=0, blank=True, null=True, verbose_name="ICP days")
    difference = models.DecimalField(max_digits=10, decimal_places=0, blank=True, null=True, verbose_name="Difference (Registry - Purchaser)")
    percentage_difference = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True, verbose_name="Percentage difference (calculated)")

    class Meta:
        verbose_name_plural = "Reports / ICP days comparison, GR-100"
        unique_together = (("consumption_period","revision_cycle","balancing_area","poc",
        "network","rec_participant","submission_type"),)

    def __str__(self):
        return "{}".format(self.consumption_period)

class ICPCSum(models.Model):
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    revision_cycle = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Revision cycle")
    rec_participant = models.CharField(max_length=4, verbose_name="Participant ID")
    submission_type = models.CharField(max_length=3, choices=[('HHR', 'HHR'), ('NHH', 'NHH')], verbose_name="Submission type")
    difference = models.DecimalField(max_digits=10, decimal_places=0, blank=True, null=True, verbose_name="Difference (Registry - Purchaser)")

    class Meta:
        verbose_name_plural = "Reports / ICP days comparison summary, GR-150"
        unique_together = (("consumption_period","revision_cycle","rec_participant","submission_type"),)

    def __str__(self):
        return "{}".format(self.consumption_period)


class ESupSub(models.Model):
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    revision_cycle = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Revision cycle")
    nsp = models.CharField(max_length=12, blank=True, null=True, verbose_name="NSP")
    grid_nsp = models.CharField(max_length=12, blank=True, null=True, verbose_name="Grid NSP")   
    balancing_area = models.CharField(max_length=12, verbose_name="Balancing area")
    rec_participant = models.CharField(max_length=4, verbose_name="Participant ID")
    total_consumption = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Total trader consumption from submissions")
    total_sales = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Total trader sales (electricity supplied)")
    difference_kwh = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Difference kWh")
    sales_submission_ratio = models.DecimalField(max_digits=16, decimal_places=4, blank=True, null=True, verbose_name="Sales/submission ratio")

    class Meta:
        verbose_name_plural = "Reports / Electricity supplied & submitted comparison, GR-130"
        unique_together = (("consumption_period","revision_cycle","nsp","grid_nsp","balancing_area","rec_participant"),)

    def __str__(self):
        return "{}".format(self.consumption_period)

class Accy(models.Model):
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption period")
    revision_cycle = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Revision cycle")
    balancing_area = models.CharField(max_length=12, verbose_name="Balancing area")
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    network = models.CharField(max_length=4, verbose_name="Network ID")
    rec_participant = models.CharField(max_length=4, verbose_name="Participant ID")
    submission_type = models.CharField(max_length=3, choices=[('HHR', 'HHR'), ('NHH', 'NHH')], verbose_name="Submission type")
    total_monthly_submission_volume = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Total monthly submission volume")
    total_monthly_historical_estimate_volume = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Total historical estimate volume")
    percentage_historical_estimate = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Percentage of historical estimate in this revision's submission")
    percentage_variation_initial_revision = models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Percentage variation of this revision's submission volume against the initial revision cycle")
    percentage_variation_historical_estimate =  models.DecimalField(max_digits=16, decimal_places=2, blank=True, null=True, verbose_name="Percentage variation of this revision's historical estimate against the historical estimate in the initial revision cycle")

    class Meta:
        verbose_name_plural = "Reports / Purchasers' submission accuracy, GR-170"
        unique_together = (("consumption_period","revision_cycle","balancing_area","poc",
        "network","rec_participant","submission_type"),)

    def __str__(self):
        return "{}".format(self.consumption_period)

