from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User, Group
from django.urls import reverse
from django.db.models.signals import post_save
from django.core.mail import EmailMessage, BadHeaderError
from django.template.loader import get_template
from django.http import HttpResponse
from django.dispatch import receiver
from utils.inputs.choices import *
from utils.inputs.registryapi import *
from utils.models import *
import datetime
import uuid

lcc = list(LossCategoryCodes.objects.filter(network__in=[i for (i,j) in NETWORK_CODES]).distinct().values_list('loss_category_code', flat=True))
LOSS_CATEGORY = [(x,y) for x,y in zip(lcc,lcc)]


# Create your models here.
class EventNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Reports / Events"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename

class CustomerProfile(models.Model):
    # key information
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(User, null=True, on_delete=models.CASCADE)
    customer_no = models.CharField(max_length=8, unique=True)
    # profile information
    customer_title = customer_title = models.CharField(max_length=20, blank=True, null=True, verbose_name="Customer title")
    customer_firstname = models.CharField(max_length=75, verbose_name="First name")
    customer_middlename = models.CharField(max_length=75, blank=True, verbose_name="Middle name")
    customer_lastname = models.CharField(max_length=75, verbose_name="Last name")
    # contact information
    phone = models.CharField(max_length=30, verbose_name="Phone number")
    mobile = models.CharField(max_length=30, blank=True, verbose_name="Mobile number")
    email = models.CharField(max_length=30, verbose_name="Email")
    # Registry required information / remove as required for individual premises 
    medically_dependent_customer = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], verbose_name="Medically Dependent Customer")
    medical_restriction_type = models.CharField(max_length=3, choices=[('MDN', 'Medically dependent customer notified'), ('MDV', 'Medically dependent customer verified')],  blank=True, null=True, verbose_name="Medical restriction type")
    vulnerable_customer = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], verbose_name="Vulnerable Customer")     # medically dependent vulnerable customer

    class Meta:
        verbose_name_plural = "Customer / Customer Profiles"

    def __str__(self):
        return "{}, {} ({})".format(self.customer_lastname, self.customer_firstname, self.customer_no)

    def save(self, *args, **kwargs):

        if self._state.adding:
            # Add customer number
            self.customer_no = uuid.uuid4().hex[:8].upper()
            # If user exists, assign customer/premises to existing user
            if self.email in [i.username for i in User.objects.all()]:
                existing_user = User.objects.get(username=self.email)
                self.user = existing_user
            else:
            # Add new user login details
                new_user = User.objects.create_user(username=self.email,
                                        email=self.email,
                                        first_name=self.customer_firstname,
                                        last_name=self.customer_lastname,
                                        password=str(self.customer_no)[::-1].lower())   # set temporary password as reverse lower case account_no
                customer_group = Group.objects.get(name='customer')
                customer_group.user_set.add(new_user)
                new_user.is_active=True
                new_user.is_staff=False
                new_user.is_superuser=False
                new_user.save()
                self.user = new_user

            super(CustomerProfile, self).save(*args, **kwargs)

        else:
            self.customer_no = self.customer_no
            super(CustomerProfile, self).save(*args, **kwargs)


class Customers(models.Model):
    customer_profile = models.ForeignKey(CustomerProfile, null=True, blank=True, on_delete=models.CASCADE)
    # key information
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(User, null=True, on_delete=models.CASCADE)
    customer_no = models.CharField(max_length=8, unique=True)
    icp_identifier = models.CharField(max_length=15, unique=True, verbose_name="ICP identifier")

    # profile information
    customer_title = customer_title = models.CharField(max_length=20, blank=True, null=True, verbose_name="Customer title")
    customer_firstname = models.CharField(max_length=75, verbose_name="First name")
    customer_middlename = models.CharField(max_length=75, blank=True, verbose_name="Middle name")
    customer_lastname = models.CharField(max_length=75, verbose_name="Last name")
    
    # contact information
    phone = models.CharField(max_length=30, verbose_name="Phone number")
    mobile = models.CharField(max_length=30, blank=True, verbose_name="Mobile number")
    email = models.CharField(max_length=30, verbose_name="Email")

    # Registry required information 
    start_date = models.DateField(blank=True, null=True, verbose_name="Contract start date")
    finalled_date = models.DateField(blank=True, null=True, verbose_name="Contract end date")
    active = models.BooleanField(default=False, blank=True, verbose_name="Customer account is active")
    medically_dependent_customer = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], verbose_name="Medically Dependent Customer")
    medical_restriction_type = models.CharField(max_length=3, choices=[('MDN', 'Medically dependent customer notified'), ('MDV', 'Medically dependent customer verified')],  blank=True, null=True, verbose_name="Medical restriction type")

    vulnerable_customer = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], verbose_name="Vulnerable Customer")     # medically dependent vulnerable customer
    install_type = models.CharField(max_length=1, choices=[('L','Load'), ('G','Generation'), ('B','Both')], default='L', verbose_name="Installation type")

    # Physical address
    address_property_name = models.CharField(max_length=75, blank=True, null=True, verbose_name='Address property name')
    address_unit = models.CharField(max_length=20, blank=True, null=True, verbose_name="Address unit")
    address_number = models.CharField(max_length=25, blank=True, null=True, verbose_name="Address number")
    address_street = models.CharField(max_length=30, verbose_name="Address street")
    address_suburb = models.CharField(max_length=30, verbose_name="Address suburb")
    address_town = models.CharField(max_length=30, blank=True, null=True, verbose_name="Address town")
    address_postcode = models.DecimalField(max_digits=4, decimal_places=0, blank=True, null=True, verbose_name="Address postcode")
    address_region = models.CharField(max_length=20, choices=REGION_CHOICES, verbose_name="Address region")
    
    anzsic = models.CharField(max_length=7, choices=ANZSIC_TYPE_CHOICES, blank=True, default='000000', verbose_name="ANZSIC code")
    
    # Metering fields
    mep = models.CharField(max_length=4, choices=MEP_CODES, verbose_name="MEP code")
    ami_flag = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], default='Y', verbose_name="AMI flag")
    unm_flag = models.CharField(max_length=1, choices=[('Y','Yes'), ('N','No')], default='N', verbose_name="UNM flag")
    submission_type = models.CharField(max_length=3, choices=[('HHR','HHR Half-hour'), ('NHH','NHH Non half-hour')], default='HHR', verbose_name="Submission Type")
    
    highest_metering_category = models.DecimalField(max_digits=1, decimal_places=0, verbose_name="Highest Metering Category")
    meter_channel_count = models.DecimalField(max_digits=3, decimal_places=0, verbose_name="Meter Channel Count")

    # Network information
    customer_category = models.ForeignKey(RetailPricePlan, on_delete=models.PROTECT)
    network = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network Code")
    price_category_code = models.ForeignKey(NetworkPricingCategory, on_delete=models.PROTECT)
    poc = models.ForeignKey(NetworkSupplyPoints, on_delete=models.PROTECT)
    rec_type = models.CharField(max_length=2, choices=RECONCILIATION_TYPE, default='GN', verbose_name="Reconciliation type")
    profiles = models.CharField(max_length=25, default="HHR", verbose_name="Profile")
    loss_category_code = models.ForeignKey(LossCategoryCodes, on_delete=models.PROTECT)
    dedicated_nsp = models.CharField(max_length=1, choices=[('Y','Dedicated'), ('N','Not dedicated')], default='N', verbose_name="Dedicated NSP")

    # Registry validation checks
    last_validated_at = models.DateField(verbose_name="Last validated against Registry at")

    class Meta:
        verbose_name_plural = "Customer / Customer Database"

    def __str__(self):
        return "{}".format(self.icp_identifier)

    def clean(self):
        result, category, propertyname, data = validate_customer(id=self.icp_identifier)
        if result!='CanSupply':
            raise ValidationError('Failed Registry validation. Please check the ICP details.')

    def save(self, *args, **kwargs):

        if (self.active) and (self.start_date==None):
            self.start_date = datetime.datetime.today().date()      # Set active date as at status update date
            self.finalled_date = None
        elif not (self.active) and (self.finalled_date==None):
            self.start_date = self.start_date       # Keep start date
            self.finalled_date = datetime.datetime.today().date()   # But set finalled date as date of inactive status
    
        if self._state.adding:
            # Add customer number
            self.customer_no = uuid.uuid4().hex[:8].upper()
            if self.email in [i.username for i in User.objects.all()]:
                existing_user = User.objects.get(username=self.email)
                self.user = existing_user   # if user exists, assign customer/premises to existing user
            else:
                # Add new user login
                new_user = User.objects.create_user(username=self.email,
                                        email=self.email,
                                        first_name=self.customer_firstname,
                                        last_name=self.customer_lastname,
                                        password=str(self.customer_no)[::-1].lower())   # set temporary password as reverse lower case account_no
                customer_group = Group.objects.get(name='customer')
                customer_group.user_set.add(new_user)
                new_user.is_active=True
                new_user.is_staff=False
                new_user.is_superuser=False
                new_user.save()
                self.user = new_user
            # Use Registry API to validate and populate fields
            result, category, propertyname, data = validate_customer(id=self.icp_identifier)
            if result=='CanSupply':
                # property address
                self.address_property_name = data[0]['Address']['PropertyNameOrDescription']
                self.address_property_name = self.address_property_name if self.address_property_name != '' else None
                self.address_unit = data[0]['Address']['PhysicalAddressUnit']
                self.address_number = data[0]['Address']['PhysicalAddressNumber']
                self.address_street = data[0]['Address']['PhysicalAddressStreet']
                self.address_suburb = data[0]['Address']['PhysicalAddressSuburb']
                self.address_town = data[0]['Address']['PhysicalAddressTown']
                self.address_region = data[0]['Address']['PhysicalAddressRegion']
                self.address_postcode = data[0]['Address']['PhysicalAddressPostCode']

                # Auto fill premises details
                price_code = NetworkPricingCategory.objects.get(price_category_code=category['DistributorPriceCategoryCode']).price_category_code
                self.network = NetworkPricingCategory.objects.get(price_category_code=category['DistributorPriceCategoryCode']).network
                self.mep = category['MeteringEquipmentProviderParticipantID']
                self.price_category_code = NetworkPricingCategory.objects.get(price_category_code=category['DistributorPriceCategoryCode'])
                self.loss_category_code = LossCategoryCodes.objects.filter(network=self.network,loss_category_code=category['DistributorLossCategoryCode']).order_by('-start_date').first()                
                self.poc = NetworkSupplyPoints.objects.get(rgst_poc=category['POC'],distributor=self.network,nsp_network=self.network)
                self.customer_category = RetailPricePlan.objects.get(network=self.network, networkcategory=price_code, mepcode=self.mep, poc=category['POC'])
                self.last_validated_at = datetime.date.today()  # Log validation checks on customer account
            else:
                raise ValidationError('Failed Registry validation. Please check the ICP details.')

            super(Customers, self).save(*args, **kwargs)

        else:
            self.customer_no = self.customer_no
            super(Customers, self).save(*args, **kwargs)
        

@receiver(post_save, sender=Customers)
def send_customer_induction_email(sender, instance, created, **kwargs):
    if (created and instance.active):
        email = instance.email
        user = instance.user
        password = str(instance.customer_no)[::-1].lower()      # set temporary password as reverse lower case account_no
        replyto = 'info@tensor.co.nz'

        try:
            ctx = {
                'firstname': instance.customer_firstname,
                'lastname': instance.customer_lastname,
                'icp': instance.icp_identifier,
                'customer_no': instance.customer_no,
                'user': user,
                'network': dict(NETWORK_CODES)[instance.network],
                'password': password,
                'start_date': instance.start_date,
                'urlhome': reverse('index'),
                'urlterms': reverse('terms'),
                'urlprivacy': reverse('privacy'),
                'urloutages': reverse('outages'),
                'replyto': replyto,
                'customer': instance,
            }
            message = get_template('customers/mail.html').render(ctx)
            msg = EmailMessage(
                'Welcome to Tensor NZ',
                message,
                [],
                [email],
                [replyto],
                reply_to=[replyto],
                headers={'Message-ID': 'CheckBox'},
                )
            msg.content_subtype = "html"  # Main content is now text/html
            msg.send()

        except BadHeaderError:
            return HttpResponse('Invalid header found.')
    

class CustomerInvoices(models.Model):

    item_code = models.ForeignKey(RetailPriceComponent, on_delete=models.PROTECT)
    customer_category = models.CharField(max_length=120, verbose_name="Pricing Component Description")
    unit_amount = models.DecimalField(max_digits=12, decimal_places=4, verbose_name="Unit price ($/unit)")
    tax_amount = models.DecimalField(max_digits=12, decimal_places=4, verbose_name="Tax amount ($)")
    line_amount = models.DecimalField(max_digits=12, decimal_places=4, verbose_name="Amount ($)")
    account_code = models.DecimalField(max_digits=3, decimal_places=0, verbose_name="Account code")
    quantity = models.DecimalField(max_digits=12, decimal_places=4, verbose_name="Quantity (kWh or days)")
    invoice_number = models.CharField(max_length=12, verbose_name="Invoice Number")
    invoice_date = models.DateField(verbose_name="Invoice Date")
    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    consumption_period = models.CharField(max_length=7, verbose_name="Consumption Period")

    class Meta:
        verbose_name_plural = "Customer / Final Invoices"

    def __str__(self):
        return "{}".format(self.invoice_number)

class HalfHourReads(models.Model):

    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    meter_serial_number = models.CharField(max_length=25)
    logical_channel = models.CharField(max_length=16)
    channel_number = models.DecimalField(max_digits=3, decimal_places=0)     # must contain leading zeros
    rcc_period = models.CharField(max_length=20)
    energy_flow_direction = models.CharField(max_length=1, choices=[('I','I—Injection'), ('X','X—Load (exit)')])
    interval_number = models.IntegerField()     # Changed to IntegerField
    from_datetime = models.DateTimeField()
    to_datetime = models.DateTimeField()
    consumption_value = models.DecimalField(max_digits=12, decimal_places=4, validators = [MinValueValidator(0.0)])
    reading_type = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate'), ('M','Missing')])
    uom = models.CharField(max_length=5, choices=UOM_CHOICES)
    hhr_flag = models.CharField(max_length=1)
    filepath = models.CharField(max_length=100, blank=True, null=True)
    filename = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Data / HHR"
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
    energy_flow_direction = models.CharField(max_length=1, choices=[('I','I—Injection'), ('X','X—Load (exit)')])
    interval_number = models.CharField(max_length=3)
    from_datetime = models.DateTimeField(null=True, blank=True)
    channel_total_at_datetime = models.DateTimeField()
    channel_total_read = models.DecimalField(max_digits=12, decimal_places=4, validators = [MinValueValidator(0.0)])
    channel_total_reading_type = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate'), ('M','Missing')])
    uom = models.CharField(max_length=5, choices=UOM_CHOICES)
    hhr_flag = models.CharField(max_length=1)
    checksum = models.CharField(max_length=1)
    filepath = models.CharField(max_length=100, blank=True, null=True)
    filename = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Data / Midnight Reads"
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
    energy_flow_direction = models.CharField(max_length=1, blank=True, null=True, choices=[('I','I—Injection'), ('X','X—Load (exit)')])
    rcc_period = models.CharField(max_length=5, blank=True, null=True)
    reading_type = models.CharField(max_length=1, choices=[('A','Actual'), ('E','Estimate'), ('M','Missing')])
    register_number = models.DecimalField(max_digits=3, decimal_places=0)   # must contain leading zeros
    value = models.DecimalField(max_digits=12, decimal_places=4, validators = [MinValueValidator(0.0)])
    filepath = models.CharField(max_length=100, blank=True, null=True)
    filename = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Data / Register Reads"
        unique_together = (("icp_identifier", "meter_serial_number","timestamp",
        "stoptime","uom","logical_channel","energy_flow_direction",
        "rcc_period","register_number"),)

    def __str__(self):
        return "{}".format(self.icp_identifier)


class MissingHalfHourReads(models.Model):

    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    meter_serial_number = models.CharField(max_length=25, blank=True, null=True)
    logical_channel = models.CharField(max_length=16, blank=True, null=True)
    channel_number = models.DecimalField(max_digits=3, decimal_places=0, blank=True, null=True)     # must contain leading zeros
    rcc_period = models.CharField(max_length=20, blank=True, null=True)
    energy_flow_direction = models.CharField(max_length=1, blank=True, null=True)
    interval_number = models.IntegerField(blank=True, null=True)        # Changed to IntegerField
    from_datetime = models.DateTimeField()
    to_datetime = models.DateTimeField(blank=True, null=True)
    consumption_value = models.DecimalField(max_digits=12, decimal_places=4, blank=True, null=True)
    reading_type = models.CharField(max_length=1, blank=True, null=True)
    uom = models.CharField(max_length=5, choices=UOM_CHOICES, blank=True, null=True)
    hhr_flag = models.CharField(max_length=1, blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Data / Missing HHR"
        unique_together = (
            ("icp_identifier",
            "meter_serial_number",
            "channel_number",
            "energy_flow_direction",
            "from_datetime"),
            )

    def __str__(self):
        return "{}".format(self.icp_identifier)


class RsIcpList(models.Model):
    
    record_type = models.CharField(max_length=3)
    icp_identifier = models.ForeignKey(Customers, on_delete=models.PROTECT)
    icp_created_at = models.DateField(verbose_name='ICP creation date')
    original_commissioning = models.DateField(verbose_name='Original commissioning event date')
    event_start = models.DateField(verbose_name='Event start date')
    event_end = models.DateField(verbose_name='Event end date')
    nsp_audit_number = models.CharField(max_length=15)
    network = models.CharField(max_length=4, verbose_name="Network Code")
    poc = models.CharField(max_length=7, verbose_name="Point of Connection")
    rec_type = models.CharField(max_length=2, default='GN', verbose_name="Reconciliation type")
    dedicated_nsp = models.CharField(max_length=1, choices=[('Y','Dedicated'), ('N','Not dedicated')], default='N', verbose_name="Dedicated NSP")
    install_type = models.CharField(max_length=1, choices=[('L','Load'), ('G','Generation'), ('B','Both')], default='L', verbose_name="Installation type")
    proposed_trader = models.CharField(max_length=4, blank=True, null=True, verbose_name='Proposed trader')
    unmetered_load_details_distributor = models.CharField(max_length=50, blank=True, null=True, verbose_name='Unmetered load details - Distributor')
    shared_icp_list = models.CharField(max_length=200, blank=True, null=True, verbose_name='Shared ICP list')
    generation_capacity = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True, verbose_name='Generation capacity')
    fuel_type= models.CharField(max_length=15, blank=True, null=True, verbose_name='Fuel type')
    initially_connected = models.DateField(blank=True, null=True, verbose_name='Initially electrically connected date')
    direct_billed_status = models.CharField(max_length=11, blank=True, null=True, verbose_name='Direct billed status')
    direct_billed_details = models.CharField(max_length=60, blank=True, null=True, verbose_name='Direct billed details')
    nsp_reference = models.CharField(max_length=32, blank=True, null=True, verbose_name='NSP user reference')
    pricing_audit_number = models.CharField(max_length=15, verbose_name='Pricing audit number')
    distributor_price_category_code = models.CharField(max_length=50, verbose_name='Distributor Price Category Code')
    distributor_loss_category_code = models.CharField(max_length=7, verbose_name='Distributor Loss Category Code')
    chargeable_capacity = models.DecimalField(max_digits=9, decimal_places=2, blank=True, null=True, verbose_name='Chargeable capacity')
    distributor_installation_details = models.CharField(max_length=30, blank=True, null=True, verbose_name='Distributor Installation Details')
    pricing_user_reference = models.CharField(max_length=32, blank=True, null=True, verbose_name='Pricing User Reference')
    trader_audit_number = models.CharField(max_length=15, verbose_name='Trading Audit Number')
    trader = models.CharField(max_length=4, verbose_name='Trader')
    profile = models.CharField(max_length=25, verbose_name='Profile')
    anzsic = models.CharField(max_length=7, verbose_name='ANZSIC code')
    proposed_mep = models.CharField(max_length=4, blank=True, null=True, verbose_name='Proposed MEP')
    submission_type_hhr = models.CharField(max_length=1, verbose_name='Submission Type HHR')
    submission_type_nhh = models.CharField(max_length=1, verbose_name='Submission Type NHH')
    unm_flag = models.CharField(max_length=1, verbose_name='UNM flag')
    daily_unmetered_kwh = models.CharField(max_length=6, blank=True, null=True, verbose_name='Daily unmetered kWh')
    unmetered_load_details_trader = models.CharField(max_length=50, blank=True, null=True, verbose_name='Unmetered load details - Trader')
    trader_user_reference = models.CharField(max_length=32, blank=True, null=True, verbose_name='Trader user reference')
    metering_audit_number = models.CharField(max_length=15, verbose_name='Metering audit number')
    mep = models.CharField(max_length=4, verbose_name='MEP')
    highest_metering_category = models.DecimalField(max_digits=1, decimal_places=0, verbose_name='Highest metering category')
    meter_type_hhr = models.CharField(max_length=1, verbose_name='Meter type HHR')
    meter_type_nhh = models.CharField(max_length=1, verbose_name='Meter type NHH')
    meter_type_pp = models.CharField(max_length=1, verbose_name='Meter type PP')
    ami_flag = models.CharField(max_length=1, verbose_name='AMI flag')
    meter_channel_count = models.DecimalField(max_digits=3, decimal_places=0, verbose_name='Meter channel count')
    meter_multiplier_flag = models.CharField(max_length=1, verbose_name='Meter multiplier flag')
    metering_user_reference = models.CharField(max_length=32, blank=True, null=True, verbose_name='Metering user reference')
    status_audit_number = models.CharField(max_length=15, verbose_name='Status audit number')
    icp_status = models.CharField(max_length=3, verbose_name='ICP status')
    icp_status_reason = models.DecimalField(max_digits=2, decimal_places=0, blank=True, null=True, verbose_name='ICP status reason code')
    status_user_reference = models.CharField(max_length=32, blank=True, null=True, verbose_name='Status user reference')
    address_audit_number = models.CharField(max_length=15, blank=True, null=True, verbose_name='Address audit number')
    physical_address_unit = models.CharField(max_length=20, blank=True, null=True, verbose_name='Physical address unit')
    physical_address_number = models.CharField(max_length=25, blank=True, null=True, verbose_name='Physical address number / RAPID number')
    physical_address_region = models.CharField(max_length=20, blank=True, null=True, verbose_name='Physical address region')
    physical_address_street = models.CharField(max_length=30, blank=True, null=True, verbose_name='Physical address street')
    physical_address_suburb = models.CharField(max_length=30, blank=True, null=True, verbose_name='Physical address suburb')
    physical_address_town = models.CharField(max_length=30, blank=True, null=True, verbose_name='Physical address town')
    physical_address_postcode = models.DecimalField(max_digits=4, decimal_places=0, blank=True, null=True, verbose_name='Physical address postcode')
    address_property_name = models.CharField(max_length=75, blank=True, null=True, verbose_name='Address property name')
    gps_easting = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True, verbose_name='GPS_Easting')
    gps_northing = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True, verbose_name='GPS_Northing')
    address_user_reference = models.CharField(max_length=32, blank=True, null=True, verbose_name='Address user reference')


    class Meta:
        verbose_name_plural = "Reports / ICP List, PR-010"

    def __str__(self):
        return "{}".format(self.icp_identifier)