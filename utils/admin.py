from django.contrib import admin
from .models import *
from .resource import *
from import_export.admin import ImportExportModelAdmin

# Network pricing plan configurations

class NetworkPricingComponentInlines(admin.TabularInline):
    model = NetworkPricingComponent
    extra = 1

@admin.register(NetworkPricingCategory)
class NetworkPricingCategoryAdmin(ImportExportModelAdmin):
    resource_class = NetworkPricingCategoryResource
    inlines = [NetworkPricingComponentInlines,]
    list_display = (
        'price_category_code',
        'network',
        )
    list_filter = ('network',)
    search_fields = ['price_category_code']

@admin.register(NetworkPricingComponent)
class NetworkPricingComponentAdmin(ImportExportModelAdmin):
    resource_class = NetworkPricingComponentResource
    list_display = ("price_component_code", "price_category_code", "delivery_price","fixed_variable",)
    list_filter = ('price_category_code','fixed_variable')
    autocomplete_fields = ['price_category_code']
    search_fields = ['price_component_code']

# Retail price plan configurations

class RetailPriceComponentInlines(admin.TabularInline):
    model = RetailPriceComponent
    extra = 1

@admin.register(RetailPricePlan)
class RetailPricePlanAdmin(ImportExportModelAdmin):
    resource_class = RetailPricePlanResource
    inlines = [RetailPriceComponentInlines,]
    list_display = (
        'customer_category',
        'network',
        'networkcategory',
        'mepcode',
        'poc',
        )
    list_filter = ('network',)
    search_fields = ['customer_category']

@admin.register(RetailPriceComponent)
class RetailPriceComponentAdmin(ImportExportModelAdmin):
    resource_class = RetailPriceComponentResource
    list_display = ("item_code", "customer_category", "uom","retail_price_category",
        "rate",)
    list_filter = ('uom','customer_category')
    autocomplete_fields = ['customer_category']
    search_fields = ['item_code']

# Other static data

@admin.register(NetworkSupplyPoints)
class NetworkSupplyPointsAdmin(ImportExportModelAdmin):
    resource_class = NetworkSupplyPointsResource
    list_display = ("distributor", "rgst_poc", "nsp_network","network_type",
        "balancing_area","start_date","start_trading_period",)

@admin.register(LossCategoryCodes)
class LossCategoryCodesAdmin(ImportExportModelAdmin):
    resource_class = LossCategoryCodesResource
    list_display = ('network','loss_category_code','start_date','start_period',)

@admin.register(RegisterContentCodes)
class RegisterContentCodesAdmin(ImportExportModelAdmin):
    resource_class = RegisterContentCodesResource
    list_display = ('code_value','start_date','description',)

