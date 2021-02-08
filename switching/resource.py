from switching.models import SwitchNotifications
from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget, DateWidget
from django.forms import ValidationError
from utils.inputs import credentials
from utils.models import *
from customers.models import *
import datetime

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")


# Switch Breach report resources
class SwitchNotificationsResource(resources.ModelResource):
    sent_date = fields.Field(column_name='sent_date',
                attribute='sent_date',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)
    due_date = fields.Field(column_name='due_date',
                attribute='due_date',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)

    class Meta:
        model = SwitchNotifications
        exclude = ('id',)
        import_id_fields = ('switch_type',
            'breach_type',
            'icp_identifier',
            'defaulting_participant',
            )
        fields = [f.name for f in SwitchNotifications._meta.get_fields()]
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True
