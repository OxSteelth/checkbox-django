from import_export import resources

from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget

from reconciliation.models import *

# START OF RESOURCE CLASSES
class HHRVolsResource(resources.ModelResource):

    class Meta:
        model = HHRVols
        exclude = ('id',)
        import_id_fields = ('poc',
            'network',
            'rec_type',
            'rec_participant',
            'profiles',
            'loss_category_code',
            'flow_direction',
            'dedicated_nsp',
            'date',
            )
        fields = [f.name for f in HHRVols._meta.get_fields()]

class ICPDaysResource(resources.ModelResource):

    class Meta:
        model = ICPDays
        exclude = ('id',)
        import_id_fields = ('poc',
            'network',
            'consumption_period',
            'metering_type',
            'rec_participant',
            )
        fields = [f.name for f in ICPDays._meta.get_fields()]

class BilledResource(resources.ModelResource):

    class Meta:
        model = Billed
        exclude = ('id',)
        import_id_fields = ('poc',
            'network',
            'consumption_period',
            'rec_participant',
            )
        fields = [f.name for f in Billed._meta.get_fields()]

class HHRAggrResource(resources.ModelResource):

    class Meta:
        model = HHRAggr
        exclude = ('id',)
        import_id_fields = ('rec_participant',
            'consumption_period',
            'icp_identifier',
            'poc',
            'network',
            'flow_direction',
            )
        fields = [f.name for f in HHRAggr._meta.get_fields()]

# GS reports resources
class ICPMissResource(resources.ModelResource):

    class Meta:
        model = ICPMiss

class ICPMSumResource(resources.ModelResource):

    class Meta:
        model = ICPMSum

class ICPCompResource(resources.ModelResource):

    class Meta:
        model = ICPComp

class ICPCSumResource(resources.ModelResource):

    class Meta:
        model = ICPCSum

class ESupSubResource(resources.ModelResource):

    class Meta:
        model = ESupSub

class AccyResource(resources.ModelResource):

    class Meta:
        model = Accy