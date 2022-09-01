from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget, DateWidget, BooleanWidget
from .models import NewCustomerSignUp

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")


class NewCustomerSignUpResource(resources.ModelResource):
    industry = fields.Field(column_name='industry',
                        attribute='industry',
                        widget=ForeignkeyRequiredWidget(NewCustomerSignUp, 'code_value'),
                        saves_null_values=True)
    proposed_plan = fields.Field(column_name='proposed_plan',
                        attribute='proposed_plan',
                        widget=ForeignkeyRequiredWidget(NewCustomerSignUp, 'customer_category'),
                        saves_null_values=True)
    from_datetime = fields.Field(column_name='proposed_transfer_date',
                        attribute='proposed_transfer_date',
                        widget=DateTimeWidget(),
                        saves_null_values=True)
    class Meta:
        model = NewCustomerSignUp