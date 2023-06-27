from django.contrib import admin
from .models import *
from .resource import *
from import_export.admin import ImportExportModelAdmin
from django.shortcuts import render, redirect
from .forms import ActiveForm
from django.contrib import messages
from django.contrib.admin import SimpleListFilter
from django.db.models import Q

# Custom filters
class EffectiveNetworkComponentsFilter(SimpleListFilter):
    title = "Start Date"  # a label for our filter
    parameter_name = "networkpricingcategory__start_date"  # you can put anything here

    def lookups(self, request, model_admin):
        """
            List of values to allow admin to select
        """
        return (
            ('Current', ('Effective as of today')),
            ('Legacy', ('Archived rates (Legacy)')),
            ('Notified', ('Notified')),
        )

    def queryset(self, request, queryset):
        # This is where you process parameters selected by use via filter options:
        todays_date = datetime.datetime.today()
        if self.value()=='Current':
            return queryset.distinct().filter(
                start_date__lte=todays_date.date(),
                end_date__gte=todays_date.date(),
                )
        elif self.value()=='Legacy':
            return queryset.distinct().filter(
                Q(end_date__lte=todays_date.date()),
                )
        elif self.value()=='Notified':
            return queryset.distinct().filter(
                Q(start_date__gte=todays_date.date()),
                )
              
class PublishedRetailPlanFilter(SimpleListFilter):
    title = "Published Plans"  # a label for our filter
    parameter_name = "customer_category__published"  # you can put anything here

    def lookups(self, request, model_admin):
        """
            List of values to allow admin to select
        """
        return (
            (True, ('Published on site')),
            (False, ('Not published')),
        )

    def queryset(self, request, queryset):
        # This is where you process parameters selected by use via filter options:
        if not self.value():
            return queryset
        if self.value():
            return queryset.distinct().filter(
                published=self.value(),)

class PublishedRetailComponentFilter(SimpleListFilter):
    title = "Published Plans"  # a label for our filter
    parameter_name = "customer_category__published"  # you can put anything here

    def lookups(self, request, model_admin):
        """
            List of values to allow admin to select
        """
        return (
            (True, ('Published on site')),
            (False, ('Not published')),
        )

    def queryset(self, request, queryset):
        # This is where you process parameters selected by use via filter options:
        if not self.value():
            return queryset
        if self.value():
            return queryset.distinct().filter(
                customer_category__published=self.value(),)


class NetworkPricingComponentInlines(admin.TabularInline):
    model = NetworkPricingComponent
    extra = 1

@admin.register(NetworkPricingCategory)
class NetworkPricingCategoryAdmin(ImportExportModelAdmin):
    resource_class = NetworkPricingCategoryResource
    inlines = [NetworkPricingComponentInlines,]
    list_display = (
        'network',
        'price_category_code',
        'components',
        'active',
        )
    list_filter = ('network',)
    search_fields = ['network','price_category_code']

    def components(self, obj):
        todays_date = datetime.datetime.today()
        qs = NetworkPricingComponent.objects.filter(
            price_category_code=obj.id,
            start_date__lte=todays_date.date(),
            end_date__gte=todays_date.date(),
            )
        active_components = len(qs)
        qs = NetworkPricingComponent.objects.filter(
            price_category_code=obj.id,
            end_date__lte=todays_date.date(),
            )
        archived_components = len(qs)
        qs = NetworkPricingComponent.objects.filter(
            price_category_code=obj.id,
            start_date__gte=todays_date.date(),
            )
        notified_components = len(qs)
        return 'Active ( {} current / {} archived / {} notified )'.format(active_components, archived_components, notified_components) if (active_components + notified_components) > 0 else 'Legacy'

    components.short_description = 'No. of active components'

    def active(self, obj):
        todays_date = datetime.datetime.today()
        qs = NetworkPricingComponent.objects.filter(
            price_category_code=obj.id,
            start_date__lte=todays_date.date(),
            end_date__gte=todays_date.date(),
            )
        active_components = len(qs)
        return True if active_components > 0 else False
    
    active.boolean = True
    active.short_description = 'Active / Non-Active'

@admin.register(NetworkPricingComponent)
class NetworkPricingComponentAdmin(ImportExportModelAdmin):
    resource_class = NetworkPricingComponentResource
    list_display = ("price_category_code", "price_component_code", "start_date", "end_date", "delivery_price","fixed_variable","energy_flow_direction","unit_of_measure",'active',)
    list_filter = (EffectiveNetworkComponentsFilter,"price_category_code__network",'fixed_variable',"energy_flow_direction","unit_of_measure",)
    autocomplete_fields = ['price_category_code']
    search_fields = ['price_category_code__price_category_code','price_component_code']
    date_hierarchy = "start_date"

    def active(self, obj):
        todays_date = datetime.datetime.today()
        return True if all([obj.start_date <= todays_date.date(), obj.end_date >= todays_date.date()])  else False

    active.boolean = True
    active.short_description = 'Active / Non-Active'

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
        'title',
        'plan_type',
        'start_date',
        'end_date',
        'network',
        'networkcategory',
        'published',
        )
    list_filter = (PublishedRetailPlanFilter,'plan_type','network',)
    search_fields = [
        'customer_category',
        'network',
        'networkcategory',
        'title',
        'description',
        'plan_type',
        ]
    date_hierarchy = 'start_date'
    actions = ['toggle_published']

    def toggle_published(self, request, queryset):
        # to bulk toggle published/not published

        result = max(set([x.published for x in queryset]), key = [x.published for x in queryset].count)
        form = ActiveForm(initial={'published': result})

        if 'apply' in request.POST:

            form = ActiveForm(request.POST)

            if form.is_valid():

                queryset.update(
                    published=form.cleaned_data.get('published')
                )
                messages.add_message(request, messages.SUCCESS, "{} record(s) have been updated".format(len(queryset)))
                return redirect('/admin/utils/retailpriceplan/')

        context = self.admin_site.each_context(request)
        context.update({
                "form": form,
                "action_name": "toggle_published",
                "button_text": "Update",
                "objects": queryset,
                "title":"Set published/not published",
        })

        return render(request, 'admin/confirm.html', context)

    toggle_published.short_description = "Switch publish on site/do not publish"


@admin.register(RetailPriceComponent)
class RetailPriceComponentAdmin(ImportExportModelAdmin):
    resource_class = RetailPriceComponentResource
    list_display = ("item_code", "customer_category", "uom","retail_price_category",
        "rate","published_plans",)
    list_filter = (PublishedRetailComponentFilter,'uom','customer_category__network')
    autocomplete_fields = ['customer_category']
    search_fields = [
        'item_code',
        'customer_category__customer_category',
        'customer_category__network',
        'customer_category__networkcategory',
        'retail_price_category',
        ]
    date_hierarchy = 'customer_category__start_date'

    def published_plans(self,obj):
        qs = RetailPricePlan.objects.get(customer_category=obj.customer_category)
        return 'Published on site' if qs.published==True else 'Not published' if qs.published==False else None

    published_plans.short_description = 'Published'

# Other static data

@admin.register(NetworkSupplyPoints)
class NetworkSupplyPointsAdmin(ImportExportModelAdmin):
    resource_class = NetworkSupplyPointsResource
    search_fields = ['distributor','rgst_poc','nsp_network','balancing_area',]
    list_filter = ('network_type',)
    list_display = ("distributor", "rgst_poc", "nsp_network","network_type",
        "balancing_area","start_date","start_trading_period",)

@admin.register(LossCategoryCodes)
class LossCategoryCodesAdmin(ImportExportModelAdmin):
    resource_class = LossCategoryCodesResource
    list_display = ('network','loss_category_code','start_date','start_period',)
    search_fields = ['network','loss_category_code']

@admin.register(RegisterContentCodes)
class RegisterContentCodesAdmin(ImportExportModelAdmin):
    resource_class = RegisterContentCodesResource
    list_filter = ('discontinued',)
    search_fields = ['code_value','description',]
    list_display = ('code_value','start_date','description',)

@admin.register(ANZSICCodes)
class ANZSICCodesAdmin(ImportExportModelAdmin):
    resource_class = ANZSICCodesResource
    list_filter = ('discontinued',)
    list_display = ('code_value','start_date','description',)
    search_fields = ['code_value','description',]

