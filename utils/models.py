from django.db import models
from django.core.validators import MinValueValidator
from utils.inputs.choices import *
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
    item_code = models.CharField(max_length=14, verbose_name="Item code for billing")
    uom = models.CharField(max_length=5, choices=UOM_CHOICES, verbose_name="Unit of measure")
    retail_price_category = models.CharField(max_length=32, verbose_name="Retail price category description")
    rate = models.DecimalField(max_digits=12, decimal_places=6, verbose_name="Tariff/delivery price")

    class Meta:
        verbose_name_plural = "Retail Price Components"
        unique_together = (("customer_category", "uom", "retail_price_category"),)

    def __str__(self):
        return "{}".format(self.item_code)