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

class RetailPriceComponentAdmin(admin.TabularInline):
    model = RetailPriceComponent
    extra = 1

class RetailPricePlanAdmin(admin.ModelAdmin):
    list_display = (
        'network',
        'customer_category',
        'networkcategory',
        'mepcode',
        'losscategory',
        )
    inlines = [RetailPriceComponentAdmin,]

class NetworkSupplyPointsAdmin(admin.ModelAdmin):
    list_display = ("distributor", "rgst_poc", "nsp_network","network_type",
        "balancing_area","start_date","start_trading_period",)

class LossCategoryCodesAdmin(admin.ModelAdmin):
    list_display = ('network','loss_category_code','start_date','start_period',)

class RegisterContentCodesAdmin(admin.ModelAdmin):
    list_display = ('code_value','start_date','description',)

admin.site.register(NetworkSupplyPoints, NetworkSupplyPointsAdmin)
admin.site.register(LossCategoryCodes,LossCategoryCodesAdmin)
admin.site.register(RegisterContentCodes,RegisterContentCodesAdmin)
admin.site.register(NetworkPricingCategory,NetworkPricingCategoryAdmin)
admin.site.register(RetailPricePlan,RetailPricePlanAdmin)