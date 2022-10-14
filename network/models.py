from django.db import models
from customers.models import *
from utils.inputs.choices import *


# Create your models here.
class HeaderRecord(models.Model):
    header_record_type = models.CharField(max_length=3, choices=[("HDR","HDR")], verbose_name="Header Record", default='HDR')
    file_type =  models.CharField(max_length=7, choices=FILE_TYPES, verbose_name="File Type")
    eiep_version = models.DecimalField(max_digits=4, decimal_places=1, default=11.0, verbose_name="EIEP version")
    sender = models.CharField(max_length=20, verbose_name="Sender")
    sent_on_behalf = models.CharField(max_length=4, verbose_name="Sent on behalf of participant identifier")
    recipient_participant = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Recipient participant identifier")
    report_run_date = models.DateField(verbose_name="Report run date")
    report_run_time = models.TimeField(verbose_name="Report run time")
    unique_file_id = models.CharField(max_length=15, verbose_name="Sender")
    records = models.DecimalField(max_digits=8, decimal_places=0, verbose_name="Number of detailed records")
    report_period_start_date = models.DateField(verbose_name="Report period start date")
    report_period_end_date = models.DateField(verbose_name="Report period end date")
    report_month = models.CharField(max_length=6, verbose_name="Report month")
    utility_type = models.CharField(max_length=1, choices=[("G", "Gas"),("E","Electricity")], verbose_name="Utility type")
    file_status = models.CharField(max_length=1, choices=FILE_STATUS, default='X', verbose_name="File status")

    class Meta:
        verbose_name_plural = "Header Record HDR"

    def __str__(self):
        return self.file_type

class NetworkNotifications(models.Model):
    date_received = models.DateTimeField()
    filepath = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Reports / Network Operator Notifications"
        unique_together = (("date_received", "filepath", "filename"),)

    def __str__(self):
        return self.filename


class EIEP1(models.Model):
    detail_record_type = models.CharField(max_length=3, verbose_name="Detailed record type")
    icp_identifier =  models.ForeignKey(Customers, on_delete=models.PROTECT)
    start_date =  models.DateField(blank=True, null=True, verbose_name="Start Date")
    end_date =  models.DateField(blank=True, null=True, verbose_name="End Date")
    price_description =  models.CharField(max_length=75, blank=True, null=True, verbose_name="Price description")
    uom = models.CharField(max_length=25, blank=True, null=True, verbose_name="Unit of measure")     #
    unit_quantity = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True, verbose_name="Unit quantity")     #
    meter_read_status = models.CharField(max_length=2, blank=True, null=True, choices=METER_READ_STATUS, verbose_name="Meter read status")
    poc = models.CharField(max_length=8, blank=True, null=True, verbose_name="POC")       #
    network_participant = models.CharField(max_length=4, choices=NETWORK_CODES, verbose_name="Network participant ID")       #
    spare = models.CharField(max_length=1, blank=True, null=True, verbose_name="Spare")
    price_component_code = models.CharField(max_length=25, blank=True, null=True, verbose_name="Price component code")
    delivery_price = models.DecimalField(max_digits=12, decimal_places=6, blank=True, null=True, verbose_name="Delivery price")
    fixed_variable = models.CharField(max_length=1, blank=True, null=True, choices=FIXED_VARIABLE, verbose_name="Fixed/Variable")
    chargeable_days = models.DecimalField(max_digits=7, blank=True, null=True, decimal_places=0, verbose_name="Chargeable days")   
    network_charge = models.DecimalField(max_digits=13, decimal_places=2, blank=True, null=True, verbose_name="Network charge")
    register_content_code = models.CharField(max_length=6, blank=True, null=True, choices=RCC, verbose_name="Register content code")
    period_of_availability = models.DecimalField(max_digits=2, decimal_places=0, blank=True, null=True, verbose_name="Period of availability")
    report_month = models.CharField(max_length=6, verbose_name="Report month")
    customer_no = models.CharField(max_length=15, blank=True, null=True, verbose_name="Customer no.")     #
    consumer_no = models.CharField(max_length=15, blank=True, null=True, verbose_name="Consumer no.")     #
    invoice_date = models.DateField(blank=True, null=True, verbose_name="Invoice date")
    invoice_reference_no = models.CharField(max_length=20, blank=True, null=True, verbose_name="Invoice or invoice reference no.")
    energy_flow_direction = models.CharField(max_length=1, blank=True, null=True, verbose_name="Energy flow direction")       #

    class Meta:
        verbose_name_plural = "Requests / Detailed Billing & Volume Information, EIEP1"

    def __str__(self):
        return self.customer_no


class EIEP3(models.Model):
    detail_record_type = models.CharField(max_length=3, verbose_name="Detailed record type")
    icp_identifier =  models.ForeignKey(Customers, on_delete=models.PROTECT)
    data_stream_id = models.CharField(max_length=18, verbose_name="Data stream identifier")
    reading_type = models.CharField(max_length=2, choices=READING_TYPE, verbose_name="Reading type")
    date =  models.DateField(verbose_name="Date of measurement")
    trading_period = models.DecimalField(max_digits=2, decimal_places=0, verbose_name="Trading period")
    active_energy = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True, verbose_name="Active energy (kWh)")
    reactive_energy = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True, verbose_name="Reactive energy (kVArh)") 
    apparent_energy = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True, verbose_name="Apparent energy (kVAh)") 
    energy_flow_direction = models.CharField(max_length=1, choices=[('X', 'Export'), ('I', 'Injection')], verbose_name="Energy flow direction")       #
    data_stream_type = models.CharField(max_length=10, blank=True, null=True, verbose_name="Data stream type")

    class Meta:
        verbose_name_plural = "Requests / Half Hour Metering Information, EIEP3"

    def __str__(self):
        return self.icp_identifier.icp_identifier



class EIEP4(models.Model):
    
    detail_record_type = models.CharField(max_length=3, verbose_name="Detailed record type")
    icp_identifier =  models.ForeignKey(Customers, on_delete=models.PROTECT)
    customer_name = models.CharField(max_length=100, verbose_name="Customer name")
    phone_number_home = models.CharField(max_length=20, blank=True, null=True, verbose_name="Phone number home")
    phone_number_work = models.CharField(max_length=20, blank=True, null=True, verbose_name="Phone number work")
    phone_number_mobile = models.CharField(max_length=20, blank=True, null=True, verbose_name="Phone number mobile")
    phone_number_fax = models.CharField(max_length=15, blank=True, null=True, verbose_name="Fax number")
    email = models.CharField(max_length=254, verbose_name="Email address")
    postal_free_form = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal free form")
    postal_address_unit = models.CharField(max_length=25, blank=True, null=True, verbose_name="Postal address unit")
    postal_address_num = models.CharField(max_length=25, blank=True, null=True, verbose_name="Postal address number")
    postal_address_street = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal address street")
    postal_box = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal Box/RD")
    postal_address_suburb = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal address suburb")
    postal_address_town = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal address town")
    postal_address_postcode = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal address postcode")
    postal_address_country = models.CharField(max_length=30, blank=True, null=True, verbose_name="Postal address country")
    event_date = models.DateField(verbose_name="Event date")
    disconnection_restriction = models.CharField(max_length=1, choices=[('Y', 'Yes'), ('N', 'No')], verbose_name="Disconnection restriction")
    medical_restriction_type = models.CharField(max_length=3, choices=[('MDN', 'Medically dependent customer notified'), ('MDV', 'Medically dependent customer verified')],  blank=True, null=True, verbose_name="Medical restriction type")
    customer_no = models.CharField(max_length=15, verbose_name="Customer account number")
    consumer_no = models.CharField(max_length=15, blank=True, null=True, verbose_name="Consumer number")
    customer_title = models.CharField(max_length=20, blank=True, null=True, verbose_name="Customer title")
    surname = models.CharField(max_length=100, verbose_name="Customer surname") 
    first_name = models.CharField(max_length=100, blank=True, null=True, verbose_name="Customer first name")
    finalled_date = models.DateField(blank=True, null=True, verbose_name="Finalled date")
    consumption_start_date = models.DateField(blank=True, null=True, verbose_name="Consumption month start date")
    consumption_end_date = models.DateField(blank=True, null=True, verbose_name="Consumption month end date")

    class Meta:
        verbose_name_plural = "Requests / Customer Information, EIEP4"

    def __str__(self):
        return self.icp_identifier.icp_identifier