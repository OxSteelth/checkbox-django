from django.db import models
from utils.inputs.choices import *


TRUE_FALSE_CHOICES = (
    (True, 'Yes'),
    (False, 'No')
)

SWITCH_TYPE_CHOICES = (
    ('TR', r"I'm currently with another power company for this property"),
    ('MI', r"I'm taking over the power account from someone else"),
    ('MI', r"I'm moving or have recently moved into this property"),
)

# Create your models here.

class NewCustomerSignUp(models.Model):

    firstname = models.CharField(max_length=100, verbose_name="Customer first name")
    lastname = models.CharField(max_length=100, verbose_name="Customer last name")
    customeremail = models.EmailField(max_length=254, verbose_name="Customer email")
    icp_identifier = models.CharField(max_length=15, unique=True, verbose_name="ICP identifier")

    # user enters
    companyname = models.CharField(max_length=100, null=True, blank=True, verbose_name="Company name")
    industry = models.CharField(max_length=7, choices=ANZSIC_TYPE_CHOICES, null=True, blank=True, default='000000', verbose_name="ANZSIC code")

    phone = models.CharField(max_length=30, null=True, blank=True, verbose_name="Landline")
    mobile = models.CharField(max_length=30, null=True, blank=True, verbose_name="Mobile number")
    newconnection = models.BooleanField(choices=TRUE_FALSE_CHOICES)

    # contract details
    startdate = models.DateField(verbose_name="Contract start date")
    medicallydependent = models.BooleanField(choices=TRUE_FALSE_CHOICES, verbose_name="Medically dependent customer")
    vulnerablecustomer = models.BooleanField(choices=TRUE_FALSE_CHOICES, verbose_name="Vulnerable customer")

    # TR standard switch, MI move in switch
    switchtype = models.CharField(max_length=2, choices=SWITCH_TYPE_CHOICES, verbose_name="Switch type")
    moveindate = models.DateField(null=True, blank=True, verbose_name="Move in date")
    previousaddress = models.CharField(max_length=254, null=True, blank=True, verbose_name="Previous address")

    class Meta:
        verbose_name_plural = "New customer form"

    def __str__(self):
        return "{}".format(self.icp_identifier)
