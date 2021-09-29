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


# BILLING AND INVOICING

class CustomerInvoicesResource(resources.ModelResource):
    item_code = fields.Field(column_name='item_code',
                        attribute='item_code',
                        widget=ForeignkeyRequiredWidget(RetailPriceComponent, 'item_code'),
                        saves_null_values=False)
    icp_identifier = fields.Field(column_name='icp_identifier',
                        attribute='icp_identifier',
                        widget=ForeignkeyRequiredWidget(Customers, 'icp_identifier'),
                        saves_null_values=False)
    invoice_date = fields.Field(column_name='invoice_date',
                        attribute='invoice_date',
                        widget=DateWidget(),
                        saves_null_values=False)

    class Meta:
        model = CustomerInvoices
        exclude = ('id',)
        import_id_fields = (
            'icp_identifier',
            'invoice_date',
            'invoice_number',
            'item_code',
            'consumption_period'
            )
        fields = [f.name for f in CustomerInvoices._meta.get_fields()]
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
                saves_null_values=True)

    def before_import_row(self, row, **kwargs):

        # Check if Customer database fields are consistent with Registry PR-010 file

        our_fields = [
            # icp_status
            # trader
            'profiles',
            'mep',
            'unm_flag',
            # 'submission_type',
            # submission_type_nhh
            'anzsic',
            'ami_flag',
            'highest_metering_category',
            'meter_channel_count',

            'network',
            'poc',
            'dedicated_nsp',
            'loss_category_code',
            'price_category_code__price_category_code',
            
            'address_unit',
            'address_number',
            'address_street',
            'address_suburb',
            'address_region',
            'address_postcode',
            'address_property_name',
            'install_type',
            ]

        rgst_fields = [
            # 'icp_status',   # is 000 Ready or 002 Active
            # 'trader',       # is equal to 'trader' variable

            'profile',      # is consistent with our db
            'mep',          # is consistent with our db
            # proposed_mep  need to ensure is not null and consistent with mep
            'unm_flag',     # is consistent with our db
            # 'submission_type_hhr',  # is 'Y' for HHR only, and consistent with our database
            # 'submission_type_nhh',  # is 'N' for HHR only, and consistent with our database
            
            'anzsic',         # is consistent with our db
            'ami_flag',         # is 'Y'
            'highest_metering_category',    # is 1 or 2 only
            'meter_channel_count',

            'network',
            'poc',
            'dedicated_nsp',
            'distributor_loss_category_code',
            'distributor_price_category_code',

            'physical_address_unit',
            'physical_address_number',
            'physical_address_street',
            'physical_address_suburb',
            'physical_address_region',
            'physical_address_postcode',
            'address_property_name',
            'install_type',
            ]

        p_row = Customers.objects.values_list(*our_fields).get(
            icp_identifier=str(row['icp_identifier']))

        lastValidatedAt = Customers.objects.values_list('last_validated_at', flat=True).get(
            icp_identifier=str(row['icp_identifier']))
        eventStartDate = datetime.datetime.strptime(row['event_start'], "%d/%m/%Y").date()
        eventEndDate = datetime.datetime.strptime(row['event_end'], "%d/%m/%Y").date()

        if eventEndDate >= lastValidatedAt >= eventStartDate:

            rgst_values = [dict(row)[x] for x in rgst_fields]
            db_values = [p_row[x] for x in our_fields]
            db_values = ['' if s is None else str(s) for s in db_values]

            registry_check_results = [i.lower() == j.lower() for i, j in zip(rgst_values, db_values)]
            # Compare other fields in Registry
            compliance_check = {
                'icp_status': row['icp_status'] in ['000', '002', '0', '2'],        # Ready of active ICP status
                'trader': row['trader'] == credentials.trader,      # Assigned as current trader
                'submission_type_hhr': all([row['submission_type_hhr'] == 'Y', row['submission_type_nhh'] == 'N']),     # Submission type HHR only
                'proposed_mep': any([row['proposed_mep'] is None, row['proposed_mep'] == row['mep']])       # No MEP switch in progress
            }

            if (False in registry_check_results) or (False in compliance_check.values()):
                registry_check_results = dict(zip(rgst_fields, registry_check_results))

                try:
                    replyto = 'commercial@3tcompany.co.nz'

                    body = 'Registry check results: ' + str(registry_check_results) + "\n"      \
                            + "\n" \
                            + 'Compliance check results: ' + str(compliance_check)  + "\n"      \
                            + "\n" \
                            + "\n" \
                            + str(zip(rgst_values, db_values))

                    msg = EmailMessage(
                        'Message from CheckBox - RCICPLIST',
                        body,
                        [],
                        ['commercial@3tcompany.co.nz'],
                        [replyto],
                        reply_to=[replyto],
                        headers={'Message-ID': 'CheckBox'},
                        )
                    msg.send()
                    
                    # print(registry_check_results)
                    # print(compliance_check)
                    
                except BadHeaderError:
                    return HttpResponse('Invalid header found.')

                chk = 'CHECK'

            else:
                chk = 'OK'

            customerUpdate = Customers.objects.get(icp_identifier=str(row['icp_identifier']))
            customerUpdate.rgst_check = chk
            customerUpdate.last_validated_at = eventEndDate
            customerUpdate.save()
                        
        return super(RsIcpListResource, self).before_import_row(row, **kwargs)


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
