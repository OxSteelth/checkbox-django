from django.db import models
from utils.inputs.choices import *
from utils.models import *
import uuid


TRUE_FALSE_CHOICES = (
    (True, 'Yes'),
    (False, 'No')
)

SWITCH_TYPE_CHOICES = (
    ('TR', r"I'm currently with another power company for this property"),
    ('MI', r"I'm taking over the power account from someone else"),
    ('MI', r"I'm moving or have recently moved into this property"),
)

SOURCE_CHOICES = (
    ('Existing customer', r"Existing customer"),
    ('Social media', r"Social media"),
    ('Referral', r"Referral / word of mouth"),
    ('Search engine', r"Google / site search"),
    ('Customer review sites', r"Customer review site"),
    ('Other', r"Other"),
)

# Create your models here.

class NewCustomerSignUp(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    firstname = models.CharField(max_length=100, verbose_name="Customer first name")
    lastname = models.CharField(max_length=100, verbose_name="Customer last name")
    email = models.EmailField(max_length=254, verbose_name="Customer email")
    icp_identifier = models.CharField(max_length=15, verbose_name="ICP identifier")
    address = models.CharField(max_length=75, verbose_name='Address')

    # user enters
    company = models.CharField(max_length=100, null=True, blank=True, verbose_name="Company name")
    nzbn = models.CharField(max_length=13, null=True, blank=True, verbose_name="New Zealand Business Number")
    industry = models.ForeignKey(ANZSICCodes, on_delete=models.PROTECT, null=True, blank=True)

    phone = models.CharField(max_length=30, verbose_name="Phone or mobile")
    new_connection = models.BooleanField(choices=TRUE_FALSE_CHOICES)

    # contract details
    # proposed_start_date = models.DateField(verbose_name="Contract start date")
    medically_dependent = models.BooleanField(choices=TRUE_FALSE_CHOICES, verbose_name="Medically dependent customer")
    vulnerable_customer = models.BooleanField(choices=TRUE_FALSE_CHOICES, verbose_name="Vulnerable customer")

    # TR standard switch, MI move in switch
    switch_type = models.CharField(max_length=2, choices=SWITCH_TYPE_CHOICES, verbose_name="Switch type")
    proposed_transfer_date = models.DateField(null=True, blank=True, verbose_name="Proposed transfer date / Move in date")
    previous_address = models.CharField(max_length=254, null=True, blank=True, verbose_name="Previous address")

    # Retail Plan
    proposed_plan = models.ForeignKey(RetailPricePlan, blank=True, null=True, on_delete=models.SET_NULL)

    # Other
    source = models.CharField(max_length=150, blank=True, null=True, choices=SOURCE_CHOICES, verbose_name="Customer source")

    class Meta:
        verbose_name_plural = "New customers"

    def __str__(self):
        return "{}".format(self.icp_identifier)
