from django.db import models
from django.core.validators import MinValueValidator
from django.forms import DateField
from utils.inputs.choices import *
import uuid

# Create your models here.

PLAN_TYPES = (
    ('Standard', r"Standard user"),
    ('Low', r"Low user"),
    ('LTC', r"LTC"),
    ('General', r"General"),
)

class NetworkPricingCategory(models.Model):
    network = models.CharField(max_length=4, verbose_name="Network")
    price_category_code = models.CharField(max_length=50, verbose_name="Network Price Category Code")

    class Meta:
        verbose_name_plural = "Network Prices"
        unique_together = (("network", "price_category_code"),)

    def __str__(self):
        return "{}".format(self.price_category_code)

class NetworkPricingComponent(models.Model):
    start_date = models.DateField(blank=True, null=True, verbose_name="Start date")
    end_date = models.DateField(blank=True, null=True, verbose_name="End date")
    price_component_code = models.CharField(max_length=25, verbose_name="Price Component Code")
    price_category_code = models.ForeignKey(NetworkPricingCategory, on_delete=models.PROTECT)
    delivery_price = models.DecimalField(max_digits=24, decimal_places=4, blank=True, null=True, verbose_name="Delivery price")
    fixed_variable = models.CharField(max_length=1, blank=True, null=True, choices=FIXED_VARIABLE, verbose_name="Fixed/Variable")
    energy_flow_direction = models.CharField(max_length=1, blank=True, null=True, choices=[("I", "Import/Injection"),("X", "Export/Extraction"),('',"None")], verbose_name="Energy flow direction")
    unit_of_measure = models.CharField(max_length=25, blank=True, null=True, verbose_name="Unit of Measure")

    class Meta:
        verbose_name_plural = "Network Price Components"
        unique_together = (("start_date", "end_date", "price_category_code", "price_component_code"),)

    def __str__(self):
        return "{}".format(self.price_component_code)


class RetailPricePlan(models.Model):
    network = models.CharField(max_length=4, verbose_name="Network Code")
    customer_category = models.CharField(max_length=32, verbose_name="Retail Customer Category (Tensor)")
    networkcategory = models.CharField(max_length=32, verbose_name="Network Pricing Category")
    start_date = models.DateField(blank=True, null=True, verbose_name="Start date")
    end_date = models.DateField(blank=True, null=True, verbose_name="End date")
    title = models.CharField(max_length=32, blank=True, null=True, verbose_name="Published title")
    plan_type = models.CharField(max_length=32, blank=True, null=True, choices=PLAN_TYPES, verbose_name="Plan type")
    description = models.CharField(max_length=120, blank=True, null=True, verbose_name="Published description")
    terms = models.TextField(max_length=120, blank=True, null=True, verbose_name="Published terms")
    published = models.BooleanField(default=False, verbose_name="Published / not published")

    class Meta:
        verbose_name_plural = "Retail Price Plans"
        unique_together = (("network", "customer_category", "networkcategory", "start_date", "end_date"),)

    def __str__(self):
        return self.customer_category

class RetailPriceComponent(models.Model):
    customer_category = models.ForeignKey(RetailPricePlan, on_delete=models.PROTECT)
    item_code = models.CharField(max_length=32, unique=True, verbose_name="Item code for billing")
    uom = models.CharField(max_length=5, choices=UOM_CHOICES, verbose_name="Unit of measure")
    retail_price_category = models.CharField(max_length=32, verbose_name="Retail price category description")
    rate = models.DecimalField(max_digits=12, decimal_places=6, verbose_name="Tariff/delivery price")

    class Meta:
        verbose_name_plural = "Retail Price Components"
        unique_together = (("customer_category", "item_code"),)

    def __str__(self):
        return "{}".format(self.item_code)

class NetworkSupplyPoints(models.Model):

    distributor = models.CharField(max_length=4, verbose_name="Distributor (Owner)")
    rgst_poc = models.CharField(max_length=7, verbose_name="Registry Point of Connection")
    nsp_network = models.CharField(max_length=4, verbose_name="NSP Network")
    nsp_description = models.CharField(max_length=32, verbose_name="NSP Description")
    parent_poc = models.CharField(max_length=7, blank=True, null=True, verbose_name="Parent Point of Connection")
    parent_network = models.CharField(max_length=4, blank=True, null=True, verbose_name="Parent Network")
    balancing_area = models.CharField(max_length=12, verbose_name="Balancing Area")
    network_type = models.CharField(max_length=1, choices=[('G','Grid'), ('E','Embedded'), ('I','Interconnection Point')], verbose_name="Network Type")
    sb_icp =  models.CharField(max_length=15, blank=True, null=True, verbose_name="SB ICP Identifier")
    active =  models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], verbose_name="Active")
    start_date = models.DateField(verbose_name="Start Date")
    start_trading_period = models.CharField(max_length=2, verbose_name="Start Trading Period")
    end_date = models.DateField(blank=True, null=True, verbose_name="End Trading Date")
    end_trading_period = models.CharField(max_length=2, blank=True, null=True, verbose_name="End Period")
    input_datetime = models.DateTimeField(verbose_name="Input Datetime")
    input_by = models.CharField(max_length=4, verbose_name="Input By")
    delete_datetime = models.DateTimeField(blank=True, null=True, verbose_name="Delete Datetime")
    delete_by = models.CharField(max_length=4, blank=True, null=True, verbose_name="Delete By")

    class Meta:
        verbose_name_plural = "Static Data / Network Supply Points"
        unique_together = (("distributor", "rgst_poc", "nsp_network","network_type",
        "balancing_area","start_date","start_trading_period"),)

    def __str__(self):
        return "{}".format(self.rgst_poc)


class LossCategoryCodes(models.Model):
    network = models.CharField(max_length=4, verbose_name="Network Participant Identifier")
    loss_category_code = models.CharField(max_length=7, verbose_name="Distributor Loss Category Code")
    loss_factor_consumption = models.DecimalField(max_digits=5, decimal_places=4, verbose_name="Loss Factor Consumption")
    loss_factor_generation = models.DecimalField(max_digits=5, decimal_places=4, blank=True, null=True, verbose_name="Loss Factor Generation")
    start_date = models.DateField(verbose_name="Start date")
    end_date = models.DateField(blank=True, null=True, verbose_name="End date")
    start_period = models.DecimalField(max_digits=2, decimal_places=0, blank=True, null=True, verbose_name="Start period")
    end_period = models.DecimalField(max_digits=2, decimal_places=0, blank=True, null=True, verbose_name="End period")
    last_updated = models.DateTimeField(verbose_name="Last updated")

    class Meta:
        verbose_name_plural = "Static Data / Loss Category Codes"

    def __str__(self):
        return "{}".format(self.loss_category_code)


class RegisterContentCodes(models.Model):
    code_value = models.CharField(max_length=15, verbose_name="Code value")
    description = models.TextField(verbose_name="Description")
    start_date = models.DateField(verbose_name="Start date")
    end_date = models.DateField(blank=True, null=True, verbose_name="End date")
    discontinued = models.CharField(max_length=1, verbose_name="Discontinued")

    class Meta:
        verbose_name_plural = "Static Data / Register Content Codes"

    def __str__(self):
        return "{}".format(self.code_value)

    
class ANZSICCodes(models.Model):
    code_value = models.CharField(blank=True, null=True, max_length=7, verbose_name="Code value")
    description = models.CharField(blank=True, null=True, max_length=120, verbose_name="Description")
    start_date = models.DateField(blank=True, null=True, verbose_name="Start date")
    end_date = models.DateField(blank=True, null=True, verbose_name="End date")
    discontinued = models.CharField(max_length=1, blank=True, null=True, verbose_name="Discontinued")

    class Meta:
        verbose_name_plural = "Static Data / ANZSIC codes"

    def __str__(self):
        return "{} - {}".format(self.code_value, self.description)