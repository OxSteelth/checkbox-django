from import_export import fields, resources, widgets
from import_export.widgets import ForeignKeyWidget, DateTimeWidget

from customers.models import *

class ForeignkeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field+ " required")


class HHRResource(resources.ModelResource):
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

    class Meta:
        model = HHR
        exclude = ('id',)
        import_id_fields = ('icp_identifier', 'meter_serial_number','logical_channel',
                'channel_number','rcc_period','energy_flow_direction','interval_number',
                'from_datetime','to_datetime','uom','hhr_flag')
        fields = ('id', 'icp_identifier_id', 'meter_serial_number', 'logical_channel',
                  'channel_number', 'rcc_period', 'energy_flow_direction',
                  'interval_number', 'from_datetime', 'to_datetime', 'consumption_value',
                  'reading_type', 'uom', 'hhr_flag')
        clean_model_instances = True

class HHREODLResource(resources.ModelResource):
    icp_identifier = fields.Field(column_name='icp_identifier',
                        attribute='icp_identifier',
                        widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                        saves_null_values=False)
    channel_total_at_datetime = fields.Field(column_name='channel_total_at_datetime',
                        attribute='channel_total_at_datetime',
                        widget=DateTimeWidget(),
                        saves_null_values=False)
    class Meta:
        model = HHREODL
        exclude = ('id',)
        import_id_fields = ('icp_identifier', 'meter_serial_number','logical_channel',
                'channel_number','rcc_period','energy_flow_direction','interval_number',
                'from_datetime','channel_total_at_datetime','uom','hhr_flag')
        fields = ('id', 'icp_identifier_id', 'meter_serial_number', 'logical_channel',
                  'channel_number', 'rcc_period', 'energy_flow_direction',
                  'interval_number', 'from_datetime', 'channel_total_at_datetime', 'channel_total_read',
                  'channel_total_reading_type', 'uom', 'hhr_flag', 'checksum')
        clean_model_instances = True

class RRResource(resources.ModelResource):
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

    class Meta:
        model = RR
        exclude = ('id',)
        import_id_fields = ('icp_identifier', 'meter_serial_number','timestamp',
            'stoptime','uom','logical_channel','energy_flow_direction',
            'rcc_period','register_number')
        fields = ('id', 'icp_identifier_id', 'meter_serial_number', 'timestamp',
                  'stoptime', 'uom', 'logical_channel', 'energy_flow_direction',
                  'rcc_period', 'reading_type', 'register_number', 'value')
        clean_model_instances = True

class MissingHHRResource(resources.ModelResource):
    from_datetime = fields.Field(column_name='from_datetime',
                    attribute='from_datetime',
                    widget=DateTimeWidget(
                        format="%Y-%m-%dT%H:%M:%S.%fZ"
                    ),
                    saves_null_values=False)
    class Meta:
        model = MissingHHR