from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget, DateWidget
from django.forms import ValidationError
from utils.inputs import credentials
from utils.models import *
import datetime
from utils.inputs.xerorequests import *

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")

# STATIC TABLES

class NetworkSupplyPointsResource(resources.ModelResource):
    start_date = fields.Field(column_name='start_date',
                attribute='start_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=False)
    end_date = fields.Field(column_name='end_date',
                attribute='end_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)
    input_datetime = fields.Field(column_name='input_datetime',
                        attribute='input_datetime',
                        widget=DateTimeWidget("%d/%m/%Y %H:%M"),
                        saves_null_values=False)
    delete_datetime = fields.Field(column_name='delete_datetime',
                        attribute='delete_datetime',
                        widget=DateTimeWidget("%d/%m/%Y %H:%M"),
                        saves_null_values=True)

    class Meta:
        model = NetworkSupplyPoints
        exclude = ('id',)
        import_id_fields = ("distributor", "rgst_poc", "nsp_network","network_type",
        "balancing_area","start_date","start_trading_period",)
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True

class RegisterContentCodesResource(resources.ModelResource):
    start_date = fields.Field(column_name='start_date',
                attribute='start_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=False)
    end_date = fields.Field(column_name='end_date',
                attribute='end_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)

    class Meta:
        model = RegisterContentCodes
        exclude = ('id',)
        import_id_fields = ('code_value','start_date',)
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True


class LossCategoryCodesResource(resources.ModelResource):
    start_date = fields.Field(column_name='start_date',
                attribute='start_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=False)
    end_date = fields.Field(column_name='end_date',
                attribute='end_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)
    last_updated = fields.Field(column_name='last_updated',
                        attribute='last_updated',
                        widget=DateTimeWidget("%d/%m/%Y %H:%M"),
                        saves_null_values=False)

    class Meta:
        model = LossCategoryCodes
        exclude = ('id',)
        import_id_fields = ('network','loss_category_code','start_date','start_period',)
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True

class ANZSICCodesResource(resources.ModelResource):
    start_date = fields.Field(column_name='start_date',
                attribute='start_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)
    end_date = fields.Field(column_name='end_date',
                attribute='end_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)

    class Meta:
        model = ANZSICCodes
        exclude = ('id',)
        import_id_fields = ('code_value','start_date','end_date',)
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True



# NETWORK PRICING

class NetworkPricingCategoryResource(resources.ModelResource):

    class Meta:
        model = NetworkPricingCategory
        exclude = ('id',)
        import_id_fields = ('network',
            'price_category_code',
            )
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True

class NetworkPricingComponentResource(resources.ModelResource):
    start_date = fields.Field(column_name='start_date',
                attribute='start_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)
    end_date = fields.Field(column_name='end_date',
                attribute='end_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)
    price_category_code = fields.Field(column_name='price_category_code',
                        attribute='price_category_code',
                        widget=ForeignkeyRequiredWidget(NetworkPricingCategory, 'price_category_code'),
                        saves_null_values=False)

    class Meta:
        model = NetworkPricingComponent
        exclude = ('id',)
        import_id_fields = (
            'start_date',
            'end_date',
            'price_component_code',
            'price_category_code',
            )
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True


# RETAIL PRICING

class RetailPricePlanResource(resources.ModelResource):
    plan_start_date = fields.Field(column_name='plan_start_date',
                attribute='plan_start_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)
    plan_end_date = fields.Field(column_name='plan_end_date',
                attribute='plan_end_date',
                widget=DateWidget("%d/%m/%Y"),
                saves_null_values=True)

    class Meta:
        model = RetailPricePlan
        exclude = ('id',)
        import_id_fields = ('network',
            'customer_category',
            'networkcategory',
            'plan_start_date',
            # 'end_date',
            )
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True
        use_bulk = False

class RetailPriceComponentResource(resources.ModelResource):
    customer_category = fields.Field(column_name='customer_category',
                        attribute='customer_category',
                        widget=ForeignkeyRequiredWidget(RetailPricePlan, 'customer_category'),
                        saves_null_values=False)

    def before_import_row(self, row, **kwargs):

        cat = RetailPricePlan.objects.get(customer_category=str(row['customer_category']),)
        row['item_code'] = '.'.join([str(cat),str(row['uom'])])

        return super(RetailPriceComponentResource, self).before_import_row(row, **kwargs)

    def after_import(self, dataset, result, using_transactions, dry_run, **kwargs):
        """  Update item-codes for all new/updated rows in the DB on Xero """
        
        if not dry_run:
            try:
                # only updates item codes that are new or updated 
                ls = [i.object_id for i in result.rows if (i.import_type=='new' or i.import_type=='update')]
                ls = [RetailPriceComponent.objects.get(id=x).item_code for x in ls]

                if ls:
                    json_result = XeroRequestsUpdateItems(ls)
                    print(ls, json_result)

            except AttributeError as e:
                print("Error", e)


    class Meta:
        model = RetailPriceComponent
        exclude = ('id',)
        import_id_fields = (
            'customer_category',
            'uom',
            )
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True
        use_bulk = False