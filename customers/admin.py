from django.contrib import admin
from .models import *

# Register your models here.
class CustomersAdmin(admin.ModelAdmin):
    list_display = ('customer_no','icp_identifier', 'customer_firstname', 'customer_lastname', 'mep', 'poc')

admin.site.register(Customers, CustomersAdmin)

class HHRAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'meter_serial_number', 
    'logical_channel', 'channel_number', 'from_datetime', 'to_datetime', 'interval_number')

admin.site.register(HHR, HHRAdmin)
admin.site.register(HHREODL)
admin.site.register(RR)


class NetworkPricingComponentAdmin(admin.TabularInline):
    model = NetworkPricingComponent
    extra = 1

class NetworkPricingCategoryAdmin(admin.ModelAdmin):
    list_display = (
        'price_category_code',
        'network',
        )
    inlines = [NetworkPricingComponentAdmin,]

admin.site.register(NetworkPricingCategory,NetworkPricingCategoryAdmin)

