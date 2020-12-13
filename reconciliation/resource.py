from import_export import resources

from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget

from reconciliation.models import *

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
        model = HHRVols

class ICPDaysResource(resources.ModelResource):

    class Meta:
        model = ICPDays

class BilledResource(resources.ModelResource):

    class Meta:
        model = Billed


class HHRAggrResource(resources.ModelResource):

    class Meta:
        model = HHRAggr


# GS reports resources
class ICPMissResource(resources.ModelResource):

    class Meta:
        model = ICPMiss

class ICPCompResource(resources.ModelResource):

    class Meta:
        model = ICPComp

class ESupSubResource(resources.ModelResource):

    class Meta:
        model = ESupSub

class AccyResource(resources.ModelResource):

    class Meta:
        model = Accy