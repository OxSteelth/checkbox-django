from import_export import resources
from import_export import fields, resources, widgets
from import_export.widgets import *

from network.models import *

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