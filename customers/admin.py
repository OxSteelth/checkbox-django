from django.contrib import admin
from .models import Customers
from .models import HHR, HHREODL, RR

# Register your models here.
class CustomersAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'customer_firstname', 'customer_lastname', 'network', 'mep', 'poc')

admin.site.register(Customers, CustomersAdmin)

class HHRAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'meter_serial_number', 
    'logical_channel', 'channel_number', 'from_datetime', 'to_datetime', 'interval_number')

admin.site.register(HHR, HHRAdmin)
admin.site.register(HHREODL)
admin.site.register(RR)