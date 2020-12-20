from django.db import models
from django.core.validators import MinValueValidator
from utils.choices import *
import uuid

# Create your models here.

class NetworkPricingCategory(models.Model):
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    price_category_code = models.CharField(max_length=50, choices=PRICE_CATEGORY, verbose_name="Price Category Code")

    class Meta:
        verbose_name_plural = "Network Pricing Categories"

    def __str__(self):
        return "{}".format(self.price_category_code)

class NetworkPricingComponent(models.Model):
    price_component_code = models.CharField(max_length=25, choices=PRICE_COMPONENT_CODES, verbose_name="Price Component Code")
    price_category_code = models.ForeignKey(NetworkPricingCategory, on_delete=models.PROTECT)
    delivery_price = models.DecimalField(max_digits=12, decimal_places=6, blank=True, null=True, verbose_name="Delivery price")
    fixed_variable = models.CharField(max_length=1, blank=True, null=True, choices=FIXED_VARIABLE, verbose_name="Fixed/Variable")

    class Meta:
        verbose_name_plural = "Network Pricing Components"

    def __str__(self):
        return "{}".format(self.price_component_code)

class EventNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Event notifications"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename


class RetailPricePlan(models.Model):
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    customer_category = models.CharField(max_length=32, verbose_name="Customer category description")

    class Meta:
        verbose_name_plural = "Retail Price Plans"
        unique_together = (("network", "customer_category"),)

    def __str__(self):
        return self.customer_category

class RetailPriceComponent(models.Model):
    customer_category = models.ForeignKey(RetailPricePlan, on_delete=models.PROTECT)
    uom = models.CharField(max_length=5, choices=UOM_CHOICES, verbose_name="Unit of measure")
    retail_price_category = models.CharField(max_length=32, verbose_name="Retail price category description")
    rate = models.DecimalField(max_digits=12, decimal_places=6, verbose_name="Tariff/delivery price")

    class Meta:
        verbose_name_plural = "Retail Price Components"
        unique_together = (("customer_category", "uom", "retail_price_category"),)

    def __str__(self):
        return "{}".format(self.retail_price_category)


class Customers(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    customer_no = models.CharField(max_length=8, unique=True, editable=False)
    
    icp_identifier = models.CharField(max_length=15, unique=True, verbose_name="ICP identifier")
    customer_firstname = models.CharField(max_length=75, verbose_name="First name")
    customer_middlename = models.CharField(max_length=75, blank=True, verbose_name="Middle name")
    customer_lastname = models.CharField(max_length=75, verbose_name="Last name")
    
    phone = models.CharField(max_length=30, verbose_name="Phone number")
    mobile = models.CharField(max_length=30, blank=True, verbose_name="Mobile number")
    email = models.CharField(max_length=30, verbose_name="Email")

    start_date = models.DateField(verbose_name="Contract start date")
    mdvc_flag = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], verbose_name="Medically Dependent Vulnerable Customer")     # medically dependent vulnerable customer

    address_unit = models.CharField(max_length=20, blank=True, verbose_name="Address unit")
    address_number = models.CharField(max_length=25, blank=True, verbose_name="Address number")
    address_street = models.CharField(max_length=30, blank=True, verbose_name="Address street")
    address_suburb = models.CharField(max_length=30, blank=True, verbose_name="Address suburb")
    address_town = models.CharField(max_length=30, blank=True, verbose_name="Address town")
    address_postcode = models.DecimalField(max_digits=4, decimal_places=0, blank=True, null=True, verbose_name="Address postcode")
    address_region = models.CharField(max_length=20, choices=REGION_CHOICES, blank=True, verbose_name="Address region")
    
    anzsic = models.CharField(max_length=7, choices=ANZSIC_TYPE_CHOICES, blank=True, default='000000', verbose_name="ANZSIC code")
    
    mep = models.CharField(max_length=4, choices=MEP_CODES, verbose_name="MEP code")
    ami_flag = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], default='Y', verbose_name="AMI flag")
    unm_flag = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], default='N', verbose_name="UNM flag")
    submission_type = models.CharField(max_length=3, choices=[('HHR','HHR Half-hour'), ('NHH','NHH Non half-hour')], default='HHR', verbose_name="Submission Type")
    highest_metering_category = models.DecimalField(max_digits=1, decimal_places=0, verbose_name="Highest Metering Category")
    meter_channel_count = models.DecimalField(max_digits=3, decimal_places=0, verbose_name="Meter Channel Count")

    customer_category = models.ForeignKey(RetailPricePlan, on_delete=models.PROTECT)
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    price_category_code = models.ForeignKey(NetworkPricingCategory, on_delete=models.PROTECT)
    poc = models.CharField(max_length=7, choices=POC_CODES, verbose_name="Point of Connection")
    rec_type = models.CharField(max_length=2, choices=RECONCILIATION_TYPE, default='GN', verbose_name="Reconciliation type")
    profiles = models.CharField(max_length=25, default="HHR", verbose_name="Profile")
    loss_category_code = models.CharField(max_length=7, choices=LOSS_CATEGORY, verbose_name="Loss Category Code")
    dedicated_nsp = models.CharField(max_length=1, choices=[('Y','Dedicated'), ('N','Not dedicated')], default='N', verbose_name="Dedicated NSP")

    class Meta:
        verbose_name_plural = "Customer Database"

    def __str__(self):
        return "{}".format(self.icp_identifier)

    def save(self, *args, **kwargs):
        if self._state.adding:
            self.customer_no = uuid.uuid4().hex[:8].upper()
            super(Customers, self).save(*args, **kwargs)
        else:
            self.customer_no = self.customer_no
            super(Customers, self).save(*args, **kwargs)


class HalfHourReads(models.Model):

    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    meter_serial_number = models.CharField(max_length=25)
    logical_channel = models.CharField(max_length=16)
    channel_number = models.DecimalField(max_digits=3, decimal_places=0)     # must contain leading zeros
    rcc_period = models.CharField(max_length=20)
    energy_flow_direction = models.CharField(max_length=1)
    interval_number = models.CharField(max_length=3)
    from_datetime = models.DateTimeField()
    to_datetime = models.DateTimeField()
    consumption_value = models.DecimalField(max_digits=12, decimal_places=4, validators = [MinValueValidator(0.0)])
    reading_type = models.CharField(max_length=1)
    uom = models.CharField(max_length=5, choices=UOM_CHOICES)
    hhr_flag = models.CharField(max_length=1)
    
    class Meta:
        verbose_name_plural = "Half Hour Reads / Interval Data"
        unique_together = (("icp_identifier", "meter_serial_number","logical_channel",
        "channel_number","rcc_period","energy_flow_direction","interval_number",
        "from_datetime","to_datetime","uom"),)

    def __str__(self):
        return "{}".format(self.icp_identifier)

class MidnightReads(models.Model):

    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    meter_serial_number = models.CharField(max_length=25)
    logical_channel = models.CharField(max_length=16)
    channel_number = models.DecimalField(max_digits=3, decimal_places=0)     # must contain leading zeros
    rcc_period = models.CharField(max_length=20)
    energy_flow_direction = models.CharField(max_length=1)
    interval_number = models.CharField(max_length=3)
    from_datetime = models.DateTimeField(null=True, blank=True)
    channel_total_at_datetime = models.DateTimeField()
    channel_total_read = models.DecimalField(max_digits=12, decimal_places=4, validators = [MinValueValidator(0.0)])
    channel_total_reading_type = models.CharField(max_length=1)
    uom = models.CharField(max_length=5, choices=UOM_CHOICES)
    hhr_flag = models.CharField(max_length=1)
    checksum = models.CharField(max_length=1)

    class Meta:
        verbose_name_plural = "Midnight Reads"
        unique_together = (("icp_identifier", "meter_serial_number","logical_channel",
        "channel_number","rcc_period","energy_flow_direction","interval_number",
        "from_datetime","channel_total_at_datetime","uom"),)

    def __str__(self):
        return "{}".format(self.icp_identifier)


class RegisterReads(models.Model):

    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    meter_serial_number = models.CharField(max_length=25)
    timestamp = models.DateTimeField()
    stoptime = models.DateTimeField()
    uom = models.CharField(max_length=5, choices=UOM_CHOICES)
    logical_channel = models.CharField(max_length=16, blank=True, null=True)
    energy_flow_direction = models.CharField(max_length=1, blank=True, null=True)
    rcc_period = models.CharField(max_length=5, blank=True, null=True)
    reading_type = models.CharField(max_length=1)
    register_number = models.DecimalField(max_digits=3, decimal_places=0)   # must contain leading zeros
    value = models.DecimalField(max_digits=12, decimal_places=4, validators = [MinValueValidator(0.0)])

    class Meta:
        verbose_name_plural = "Register Reads"
        unique_together = (("icp_identifier", "meter_serial_number","timestamp",
        "stoptime","uom","logical_channel","energy_flow_direction",
        "rcc_period","register_number"),)

    def __str__(self):
        return "{}".format(self.icp_identifier)


class MissingHalfHourReads(models.Model):

    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    meter_serial_number = models.CharField(max_length=25)
    logical_channel = models.CharField(max_length=16, blank=True, null=True)
    channel_number = models.DecimalField(max_digits=3, decimal_places=0)     # must contain leading zeros
    rcc_period = models.CharField(max_length=20, blank=True, null=True)
    energy_flow_direction = models.CharField(max_length=1)
    interval_number = models.CharField(max_length=3, blank=True, null=True)
    from_datetime = models.DateTimeField()
    to_datetime = models.DateTimeField(blank=True, null=True)
    consumption_value = models.DecimalField(max_digits=12, decimal_places=4, blank=True, null=True)
    reading_type = models.CharField(max_length=1, blank=True, null=True)
    uom = models.CharField(max_length=5, choices=UOM_CHOICES, blank=True, null=True)
    hhr_flag = models.CharField(max_length=1, blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Missing Half Hour Reads"
        unique_together = (
            ("icp_identifier",
            "meter_serial_number",
            "channel_number",
            "energy_flow_direction",
            "from_datetime"),
            )

    def __str__(self):
        return "{}".format(self.icp_identifier)