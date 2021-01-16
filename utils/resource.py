from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget, DateWidget
from django.forms import ValidationError
from utils.inputs import credentials
from utils.models import *
import datetime

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")


# NETWORK PRICING

class NetworkPricingCategoryResource(resources.ModelResource):

    class Meta:
        model = NetworkPricingCategory
        exclude = ('id',)
        import_id_fields = ('network',
            'price_category_code',
            )

class NetworkPricingComponentResource(resources.ModelResource):
    price_category_code = fields.Field(column_name='price_category_code',
                        attribute='price_category_code',
                        widget=ForeignkeyRequiredWidget(NetworkPricingCategory, 'price_category_code'),
                        saves_null_values=False)

    class Meta:
        model = NetworkPricingComponent
        exclude = ('id',)
        import_id_fields = ('price_component_code',
            'price_category_code',
            )
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True


