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
    list_display = ('icp_identifier', 'meter_serial_number','channel_number','energy_flow_direction', 'from_datetime', 'to_datetime', 'interval_number','consumption_value')
    date_hierarchy = 'from_datetime'
    list_filter = ('icp_identifier',)

class MidnightReadsAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'meter_serial_number','channel_number','energy_flow_direction','channel_total_at_datetime', 'channel_total_read')
    date_hierarchy = 'channel_total_at_datetime'
    list_filter = ('icp_identifier',)

class RegisterReadsAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'meter_serial_number','register_number', 'timestamp', 'stoptime', 'energy_flow_direction', 'value')
    date_hierarchy = 'timestamp'
    list_filter = ('icp_identifier',)

class CustomerInvoicesAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'invoice_date', 'invoice_number','item_code', 'customer_category', 'quantity', 'unit_amount')
    date_hierarchy = 'invoice_date'
    list_filter = ('icp_identifier',)

class RsIcpListAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'mep', 'icp_status','poc', 'rec_type', 'install_type', 'address_property_name')
    list_filter = ('icp_identifier',)

admin.site.register(HalfHourReads, HalfHourReadsAdmin)
admin.site.register(MidnightReads, MidnightReadsAdmin)
admin.site.register(RegisterReads, RegisterReadsAdmin)
admin.site.register(MissingHalfHourReads)
admin.site.register(CustomerInvoices, CustomerInvoicesAdmin)
admin.site.register(Customers, CustomersAdmin)
admin.site.register(RsIcpList, RsIcpListAdmin)

admin.site.register(EventNotifications)

