from django.contrib import admin
from .models import *

# Register your models here.
class CustomersAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'customer_no',
        'icp_identifier',
        'address_unit',
        'address_number',
        'address_street',
        'address_suburb',
        'address_town',
        'address_postcode',
        'address_region',
        'customer_firstname',
        'customer_lastname',
        'customer_category',
        'price_category_code',
        'mep',
        'loss_category_code',
        'poc'
        )

class HalfHourReadsAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'meter_serial_number', 
    'logical_channel', 'channel_number', 'from_datetime', 'to_datetime', 'interval_number')

class CustomerInvoicesAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'invoice_number', 
    'item_code', 'customer_category', 'quantity', 'unit_amount')

class RsIcpListAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'mep', 'icp_status',
    'poc', 'rec_type', 'install_type', 'address_property_name')

admin.site.register(HalfHourReads, HalfHourReadsAdmin)
admin.site.register(MidnightReads)
admin.site.register(RegisterReads)
admin.site.register(MissingHalfHourReads)
admin.site.register(CustomerInvoices, CustomerInvoicesAdmin)
admin.site.register(Customers, CustomersAdmin)
admin.site.register(RsIcpList, RsIcpListAdmin)

admin.site.register(EventNotifications)

