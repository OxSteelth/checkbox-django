from django.contrib import admin
from .models import *
from .resource import *
from reversion.admin import VersionAdmin
from import_export.admin import ImportExportActionModelAdmin

# Register your models here.
@admin.register(Customers)
class CustomersAdmin(VersionAdmin, ImportExportActionModelAdmin):
    readonly_fields=(
        'user',
        'customer_no',
        'address_unit',
        'address_number',
        'address_street',
        'address_suburb',
        'address_region',
        'address_postcode',
        'mep',
        'network',
        'price_category_code',
        'poc',
        'loss_category_code',
        'last_validated_at',
        'start_date',
        'finalled_date',)
    fieldsets = (
        ('Customer Details',{
            'fields': (
                'customer_no',
                'user',
                ('customer_firstname',
                'customer_middlename',
                'customer_lastname'),
                'phone',
                'mobile',
                'email',
                'anzsic',
                'medically_dependent_customer',
                'medical_restriction_type',
                'vulnerable_customer')}),
        ('Site Information', {
            'fields': (
                'icp_identifier',
                'address_unit',
                'address_number',
                'address_street',
                'address_suburb',
                ('address_region',
                'address_postcode'),
                'mep',
                'network',
                'price_category_code',
                'poc',
                'loss_category_code',
                'last_validated_at',
            ),
            'classes': ('collapse',),
        }),
        ('Site Details', {
            'fields': (
                'install_type',
                'ami_flag',
                'unm_flag',
                'submission_type',
                'rec_type',
                'highest_metering_category',
                'meter_channel_count',
                'customer_category',
                'profiles',
                'dedicated_nsp',
                'active',
                'start_date',
                'finalled_date',
            ),
            'classes': ('collapse',),
        })
    )
    list_display = (
        'user',
        'customer_no',
        'customer_firstname',
        'customer_lastname',
        'icp_identifier',
        'address_unit',
        'address_number',
        'address_street',
        'address_suburb',
        'address_town',
        'address_postcode',
        'customer_category',
        )
    list_filter = ('active','user','customer_no','icp_identifier','address_suburb')
    search_fields = ['customer_no']
    autocomplete_fields = ['customer_category']
    date_hierarchy = 'start_date'


@admin.register(HalfHourReads)
class HalfHourReadsAdmin(ImportExportActionModelAdmin):
    resource_class = HalfHourReadsResource
    list_display = ('icp_identifier', 'meter_serial_number','channel_number','energy_flow_direction', 'from_datetime', 'to_datetime', 'interval_number','consumption_value')
    date_hierarchy = 'from_datetime'
    list_filter = ('icp_identifier','reading_type',)

@admin.register(MidnightReads)
class MidnightReadsAdmin(ImportExportActionModelAdmin):
    resource_class = MidnightReadsResource
    list_display = ('icp_identifier', 'meter_serial_number','channel_number','energy_flow_direction','channel_total_at_datetime', 'channel_total_read')
    date_hierarchy = 'channel_total_at_datetime'
    list_filter = ('icp_identifier','channel_total_reading_type',)

@admin.register(RegisterReads)
class RegisterReadsAdmin(ImportExportActionModelAdmin):
    resource_class = RegisterReadsResource
    list_display = ('icp_identifier', 'meter_serial_number','register_number', 'timestamp', 'stoptime', 'energy_flow_direction', 'value')
    date_hierarchy = 'timestamp'
    list_filter = ('icp_identifier','reading_type',)

@admin.register(CustomerInvoices)
class CustomerInvoicesAdmin(ImportExportActionModelAdmin):
    resource_class = CustomerInvoicesResource
    list_display = ('icp_identifier', 'invoice_date', 'invoice_number','item_code', 'customer_category', 'quantity', 'unit_amount')
    date_hierarchy = 'invoice_date'
    list_filter = ('icp_identifier',)

class RsIcpListAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'mep', 'icp_status','poc', 'rec_type', 'install_type', 'address_property_name')
    list_filter = ('icp_identifier',)

admin.site.register(RsIcpList, RsIcpListAdmin)

class MissingHalfHourReadsAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'meter_serial_number', 'channel_number','energy_flow_direction', 'interval_number', 'from_datetime')
    list_filter = ('icp_identifier','reading_type',)
    date_hierarchy = 'from_datetime'

admin.site.register(MissingHalfHourReads, MissingHalfHourReadsAdmin)

admin.site.register(EventNotifications)