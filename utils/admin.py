from django.contrib import admin
from .models import *
from .resource import *
from import_export.admin import ImportExportModelAdmin
from django.shortcuts import render, redirect
from .forms import ActiveForm
from django.contrib import messages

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
        'active',
        )
    list_filter = ('network','active',)
    search_fields = [
        'customer_category',
        'network',
        'networkcategory',
        'mepcode',
        'poc']
    actions = ['toggle_active']

    def toggle_active(self, request, queryset):

        result = max(set([x.active for x in queryset]), key = [x.active for x in queryset].count)
        form = ActiveForm(initial={'active': result})

        if 'apply' in request.POST:

            form = ActiveForm(request.POST)

            if form.is_valid():

                queryset.update(
                    active=form.cleaned_data.get('active')
                )
                messages.add_message(request, messages.SUCCESS, "{} record(s) have been updated".format(len(queryset)))
                return redirect('/admin/utils/retailpriceplan/')

        context = self.admin_site.each_context(request)
        context.update({
                "form": form,
                "action_name": "toggle_active",
                "button_text": "Update",
                "objects": queryset,
                "title":"Set active/non-active status",
        })

        return render(request, 'admin/confirm.html', context)

    toggle_active.short_description = "Switch active/non-active"


@admin.register(RetailPriceComponent)
class RetailPriceComponentAdmin(ImportExportModelAdmin):
    resource_class = RetailPriceComponentResource
    list_display = ("item_code", "customer_category", "uom","retail_price_category",
        "rate","active_plans",)
    list_filter = ('uom','customer_category__active')
    autocomplete_fields = ['customer_category']
    search_fields = [
        'item_code',
        'customer_category__customer_category',
        'customer_category__network',
        'customer_category__networkcategory',
        'customer_category__mepcode',
        'customer_category__poc']

    def active_plans(self,obj):
        qs = RetailPricePlan.objects.get(customer_category=obj.customer_category)
        return 'Active' if qs.active==True else 'Legacy/Discontinued' if qs.active==False else None

    active_plans.short_description = 'Active/non-active'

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

