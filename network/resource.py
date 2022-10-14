from import_export import resources
from import_export import fields, resources, widgets
from import_export.widgets import *

from network.models import *


class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")

# START OF RESOURCE CLASSES
class EIEP1Resource(resources.ModelResource):
    start_date = fields.Field(column_name='start_date',
                        attribute='start_date',
                        widget=DateWidget(),
                        saves_null_values=False)
    end_date = fields.Field(column_name='end_date',
                        attribute='end_date',
                        widget=DateWidget(),
                        saves_null_values=False)
    invoice_date = fields.Field(column_name='invoice_date',
                        attribute='invoice_date',
                        widget=DateWidget(),
                        saves_null_values=True)

    class Meta:
        model = EIEP1
        exclude = ('id',)
        import_id_fields = ('icp_identifier',
            'start_date',
            'end_date',
            'poc',
            'network_participant',
            'price_component_code',
            'report_month',
            )
        fields = [f.name for f in EIEP1._meta.get_fields()]
        # When updating rows, changing setting 'skip_unchanged=True' raises an error TypeError: cannot perform reduce with flexible type
        # clean_model_instances = True
        # skip_unchanged = True
        # report_skipped = True

class EIEP3Resource(resources.ModelResource):
    date = fields.Field(column_name='date',
                        attribute='date',
                        widget=DateWidget(),
                        saves_null_values=False)

    class Meta:
        model = EIEP3
        exclude = ('id',)
        import_id_fields = ('icp_identifier',
            'data_stream_id',
            'date',
            'trading_period',
            'energy_flow_direction',
            )
        fields = [f.name for f in EIEP3._meta.get_fields()]
        # use_bulk = True

class EIEP4Resource(resources.ModelResource):
    icp_identifier = fields.Field(column_name='icp_identifier',
                    attribute='icp_identifier',
                    widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                    saves_null_values=False)
    event_date = fields.Field(column_name='event_date',
                        attribute='event_date',
                        widget=DateWidget(),
                        saves_null_values=False)
    finalled_date = fields.Field(column_name='finalled_date',
                    attribute='finalled_date',
                    widget=DateWidget(),
                    saves_null_values=True)

    class Meta:
        model = EIEP4
        exclude = ('id',)
        import_id_fields = ('icp_identifier',
            'event_date',
            'customer_no',
            'customer_name',
            'consumption_month',
            )
        fields = [f.name for f in EIEP4._meta.get_fields()]
