from import_export import resources

from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget

import customers.models
import reconciliation.models

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")

# START OF RESOURCE CLASSES
class HHRVolsResource(resources.ModelResource):

    class Meta:
        model = reconciliation.models.HHRVols

class ICPDaysResource(resources.ModelResource):

    class Meta:
        model = reconciliation.models.ICPDays

class BilledResource(resources.ModelResource):

    class Meta:
        model = reconciliation.models.Billed


class HHRAggrResource(resources.ModelResource):

    class Meta:
        model = reconciliation.models.HHRAggr