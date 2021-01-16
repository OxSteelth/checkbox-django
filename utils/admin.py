from django.contrib import admin
from .models import *

# Register your models here.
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

class RetailPriceComponentAdmin(admin.TabularInline):
    model = RetailPriceComponent
    extra = 1

class RetailPricePlanAdmin(admin.ModelAdmin):
    list_display = (
        'network',
        'customer_category',
        )
    inlines = [RetailPriceComponentAdmin,]

admin.site.register(RetailPricePlan,RetailPricePlanAdmin)