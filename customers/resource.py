from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget, DateWidget
from django.forms import ValidationError

from customers.models import *

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")


class HalfHourReadsResource(resources.ModelResource):
    icp_identifier = fields.Field(column_name='icp_identifier',
                        attribute='icp_identifier',
                        widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                        saves_null_values=False)
    from_datetime = fields.Field(column_name='from_datetime',
                        attribute='from_datetime',
                        widget=DateTimeWidget(),
                        saves_null_values=False)
    to_datetime = fields.Field(column_name='to_datetime',
                        attribute='to_datetime',
                        widget=DateTimeWidget(),
                        saves_null_values=False)

    def before_import(self, dataset, using_transactions, dry_run, **kwargs):
        # validates for complete trading days (i.e., 46, 48 or 50 trading intervals)
        if not any([int((len(dataset)) % x)==0 for x in [46, 48, 50]]):
            raise ValidationError('Incomplete dataset')

    class Meta:
        model = HalfHourReads
        exclude = ('id',)
        import_id_fields = ('icp_identifier','meter_serial_number','logical_channel',
                'channel_number','rcc_period','energy_flow_direction','interval_number',
                'from_datetime','to_datetime','uom','hhr_flag')
        fields = [f.name for f in HalfHourReads._meta.get_fields()]
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True

class MidnightReadsResource(resources.ModelResource):
    icp_identifier = fields.Field(column_name='icp_identifier',
                        attribute='icp_identifier',
                        widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                        saves_null_values=False)
    channel_total_at_datetime = fields.Field(column_name='channel_total_at_datetime',
                        attribute='channel_total_at_datetime',
                        widget=DateTimeWidget(),
                        saves_null_values=False)
    from_datetime = fields.Field(column_name='from_datetime',
                        attribute='from_datetime',
                        widget=DateTimeWidget(),
                        saves_null_values=True)

    def before_import_row(self, row, **kwargs):
        try:
            # Check if row is monotonically increasing
            p_row = MidnightReads.objects.get(
                icp_identifier__icp_identifier=str(row['icp_identifier']),
                meter_serial_number=str(row['meter_serial_number']),
                channel_number=int(row['channel_number']),
                rcc_period=str(row['rcc_period']),
                energy_flow_direction=str(row['energy_flow_direction']),
                channel_total_at_datetime=row['channel_total_at_datetime'] + pd.DateOffset(-1),
                uom=row['uom'])
            
            if float(row['channel_total_read']) < float(p_row.channel_total_read):
                raise ValidationError('Not monotonic')
            else:
                pass
        
        except MidnightReads.DoesNotExist as e:
            print(e)

        return super(MidnightReadsResource, self).before_import_row(row, **kwargs)

    class Meta:
        model = MidnightReads
        exclude = ('id',)
        import_id_fields = ('icp_identifier', 'meter_serial_number','logical_channel',
                'channel_number','rcc_period','energy_flow_direction','interval_number',
                'from_datetime','channel_total_at_datetime','uom','hhr_flag')
        fields = [f.name for f in MidnightReads._meta.get_fields()]
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True

class RegisterReadsResource(resources.ModelResource):
    icp_identifier = fields.Field(column_name='icp_identifier',
                        attribute='icp_identifier',
                        widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                        saves_null_values=False)
    timestamp = fields.Field(column_name='timestamp',
                        attribute='timestamp',
                        widget=DateTimeWidget(),
                        saves_null_values=False)
    stoptime = fields.Field(column_name='stoptime',
                        attribute='stoptime',
                        widget=DateTimeWidget(),
                        saves_null_values=False)

    def before_import_row(self, row, **kwargs):
        try:
            # Check if row is monotonically increasing
            p_row = RegisterReads.objects.get(
                icp_identifier__icp_identifier=str(row['icp_identifier']),
                meter_serial_number=str(row['meter_serial_number']),
                register_number=int(row['register_number']),
                energy_flow_direction=str(row['energy_flow_direction']),
                stoptime=row['stoptime'] + pd.DateOffset(-1))

            if (float(row['value']) < float(p_row.value)):
                raise ValidationError('Not monotonic')
            else:
                pass

        except RegisterReads.DoesNotExist as e:
            print(e)

        return super(RegisterReadsResource, self).before_import_row(row, **kwargs)

    class Meta:
        model = RegisterReads
        exclude = ('id',)
        import_id_fields = ('icp_identifier', 'meter_serial_number','timestamp',
            'stoptime','uom','logical_channel','energy_flow_direction',
            'rcc_period','register_number')
        fields = [f.name for f in RegisterReads._meta.get_fields()]
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True

class MissingHalfHourReadsResource(resources.ModelResource):
    from_datetime = fields.Field(column_name='from_datetime',
                    attribute='from_datetime',
                    widget=DateTimeWidget(
                        format="%Y-%m-%dT%H:%M:%S.%fZ"
                    ),
                    saves_null_values=False)

    def skip_row(self, instance, original):
    # Skip row if row already exists

        for field in self.get_fields():
            try:
                if list(field.get_value(original).all()) != None:
                    return True
                elif list(field.get_value(instance).all()) != list(field.get_value(original).all()):
                    return False

            except AttributeError:
                if field.get_value(original) != None:
                    return True
                elif field.get_value(instance) != field.get_value(original):
                    return False

        return super(MissingHalfHourReadsResource, self).skip_row(instance, original)


    class Meta:
        model = MissingHalfHourReads
        exclude = ('id',)
        # fields being checked for duplicates [as 'id' is excluded]
        import_id_fields = ('icp_identifier',
            'meter_serial_number',
            'channel_number',
            'energy_flow_direction',
            'from_datetime',
            )
        # fields updated
        fields = [f.name for f in MissingHalfHourReads._meta.get_fields()]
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


# RS reports resources
class RsIcpListResource(resources.ModelResource):
    icp_identifier = fields.Field(column_name='icp_identifier',
                    attribute='icp_identifier',
                    widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                    saves_null_values=False)
    icp_created_at = fields.Field(column_name='icp_created_at',
                attribute='icp_created_at',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)
    original_commissioning = fields.Field(column_name='original_commissioning',
                attribute='original_commissioning',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)
    event_start = fields.Field(column_name='event_start',
                attribute='event_start',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)
    event_end = fields.Field(column_name='event_end',
                attribute='event_end',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)
    initially_connected = fields.Field(column_name='initially_connected',
                attribute='initially_connected',
                widget=DateWidget("%d/%m/%Y",),
                saves_null_values=False)

    class Meta:
        model = RsIcpList
        exclude = ('id',)
        import_id_fields = ('icp_identifier',
            'event_start',
            'event_end',
            )
        fields = [f.name for f in RsIcpList._meta.get_fields()]
        clean_model_instances = True
        skip_unchanged = True
        report_skipped = True
