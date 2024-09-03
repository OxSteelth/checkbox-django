from network.models import *
from django.db.models.fields import DecimalField, CharField

from customers.models import *
from django.db.models import Sum, Min, Max, F, Q, Case, When, Count, Value
from django.db.models.functions import TruncDate
from django.db.models.functions.datetime import ExtractDay

from utils.inputs.credentials import *
from datetime import date, datetime
import calendar
import pandas as pd
import re
import csv
from io import BytesIO
from io import StringIO

# RGST: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
host_rgst = 'sftp.uat.electricityregistry.co.nz'    # Change back in live host_rgst = 'sftp.electricityregistry.co.nz'
user_rgst = 'martttl'
pw_rgst = 'UY8!jCn#45Q@'
port_rgst = 22

# known_hosts_rgst = hostkey(host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst)
cnopts = pysftp.CnOpts(knownhosts=known_hosts)

s3 = boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
s3_resource = boto3.resource('s3')

def upload(data, s_filename, host, user, pw, port, sftp_dir='EIEPout'):
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)

    # Archiving to s3 bucket
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    s3.upload_fileobj(flo, bucket, 'archive_sent' + '/' + sftp_dir + '/' + s_filename)
    
    # Sending to sftp
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, sftp_dir + '/' + s_filename, confirm=False)

# EIEP PROTOCOLS

def s_eiep1(billing_month, billing_year, network, file_status):

    fields = [
        'icp_identifier',
        'icp_identifier__price_category_code__price_category_code',
        'icp_identifier__price_category_code__network',
        'icp_identifier__price_category_code__networkpricingcomponent__price_component_code',
        'icp_identifier__price_category_code__networkpricingcomponent__delivery_price',
        'icp_identifier__price_category_code__networkpricingcomponent__fixed_variable',
        'icp_identifier__customer_profile__customer_no',
        'icp_identifier__poc__rgst_poc',
        'uom',
        'energy_flow_direction',
        'rcc_period',
    ]

    # Hour and seasonal definitions
    peak_hours = [i for i in range(7,11)] + [i for i in range(17,21)]
    ofpk_hours = [i for i in range(0,24) if i not in peak_hours]

    winter_months = [i for i in range(5,10)]
    summer_months = [i for i in range(1,5)] + [i for i in range(10,13)]

    night_hours_hours = [i for i in range(0,7)]
    morning_peak_hours = [i for i in range(7,11)]
    evening_peak_hours = [i for i in range(17,21)]
    seasonal_ofpk_hours = [i for i in range(11,17)] + [i for i in range(21,24)]

    # Query dataset for billing month and network
    som_date = datetime(billing_year, billing_month, 1).date()
    eom_date = datetime(billing_year, billing_month, calendar.monthrange(billing_year, billing_month)[1]).date()
    
    qs = HalfHourReads.objects.filter(
        from_datetime__year=billing_year,
        from_datetime__month=billing_month,
        icp_identifier__price_category_code__network=network,
        # filter by effective network prices, based on billing month and year ->
        icp_identifier__price_category_code__networkpricingcomponent__start_date__lte=som_date,       # filter by network prices with effective start date before (or at) start of billing period
        icp_identifier__price_category_code__networkpricingcomponent__end_date__gte=eom_date,       # filter by network prices with effective end date after (or at) end of billing period 
        )

    # Aggregate sums for each Pricing Category Code
    qs = qs.values(*fields,)
    qs = qs.annotate(
        start_date=TruncDate(Min('from_datetime')),
        end_date=TruncDate(Max('to_datetime')),

        unit=Sum('consumption_value', filter=((Q(rcc_period__contains='UN') | Q(rcc_period__contains='IN')) & Q(energy_flow_direction='X') )),
        peak=Sum('consumption_value', filter=(Q(from_datetime__hour__in=peak_hours,) & Q(from_datetime__week_day__in=[2,3,4,5,6]) & Q(energy_flow_direction='X'))),
        ofpk=Sum('consumption_value', filter=((Q(from_datetime__hour__in=ofpk_hours,) & Q(from_datetime__week_day__in=[2,3,4,5,6]) & Q(energy_flow_direction='X')) | (Q(from_datetime__week_day__in=[1,7]) & Q(energy_flow_direction='X')))),
        injt=Sum('consumption_value', filter=Q(energy_flow_direction='I',)),

        snit=Sum('consumption_value', filter=(Q(from_datetime__month__in=summer_months,) & Q(from_datetime__hour__in=night_hours_hours) & Q(energy_flow_direction='X') )),
        smpd=Sum('consumption_value', filter=(Q(from_datetime__month__in=summer_months,) & Q(from_datetime__hour__in=morning_peak_hours) & Q(energy_flow_direction='X') )),
        sepd=Sum('consumption_value', filter=(Q(from_datetime__month__in=summer_months,) & Q(from_datetime__hour__in=evening_peak_hours) & Q(energy_flow_direction='X') )),
        sopd=Sum('consumption_value', filter=(Q(from_datetime__month__in=summer_months,) & Q(from_datetime__hour__in=seasonal_ofpk_hours) & Q(energy_flow_direction='X') )),
        wnit=Sum('consumption_value', filter=(Q(from_datetime__month__in=winter_months,) & Q(from_datetime__hour__in=night_hours_hours) & Q(energy_flow_direction='X') )),
        wmpd=Sum('consumption_value', filter=(Q(from_datetime__month__in=winter_months,) & Q(from_datetime__hour__in=morning_peak_hours) & Q(energy_flow_direction='X') )),
        wepd=Sum('consumption_value', filter=(Q(from_datetime__month__in=winter_months,) & Q(from_datetime__hour__in=evening_peak_hours) & Q(energy_flow_direction='X') )),
        wopd=Sum('consumption_value', filter=(Q(from_datetime__month__in=winter_months,) & Q(from_datetime__hour__in=seasonal_ofpk_hours) & Q(energy_flow_direction='X') )),

        ctrl=Sum('consumption_value', filter=(Q(rcc_period__contains='CN') & Q(energy_flow_direction='X') )),
        deft=Sum('consumption_value', filter=((Q(rcc_period__contains='UN') | Q(rcc_period__contains='IN')) & Q(energy_flow_direction='X') )),

        pwrf=Sum('consumption_value', filter=(Q(uom__contains='KVARH'))),
        )

    # Total $ billing amount for each Price Category Code 
    qs = qs.annotate(
        reading_type_c = Count('reading_type', filter=Q(reading_type='E')),
        reading_type = Case(
            When(reading_type_c__gt = 0, then=Value('E')), default=Value('A'), output_field=CharField()
        ),
        unit_quantity = Case(
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='PEAK', then='peak'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='OFPK', then='ofpk'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='24UC', then='unit'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='AICO', then='unit'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='INJT', then='injt'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='FIXD', then=1),

            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='SNIT', then='snit'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='SMPD', then='smpd'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='SEPD', then='sepd'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='SOPD', then='sopd'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='WNIT', then='wnit'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='WMPD', then='wmpd'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='WEPD', then='wepd'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='WOPD', then='wopd'),

            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='CTRL', then='ctrl'),
            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='DEFT', then='deft'),

            When(icp_identifier__price_category_code__networkpricingcomponent__price_component_code__contains='PWRF', then='pwrf'),

            # ADD COMMERCIAL PRICING COMPONENT CODES: CAPY, DAMD, DEXA, SLDI, DMND, TMMP, TMCP
            # Done: PWRF,
        ),
        chargeable_days = Case(
            When(icp_identifier__price_category_code__networkpricingcomponent__fixed_variable='F', then=ExtractDay(TruncDate(F('end_date')) - TruncDate(F('start_date'))) + 1),
        ),
        network_charge = Case(
            When(icp_identifier__price_category_code__networkpricingcomponent__fixed_variable='F', then=F('chargeable_days') * F('icp_identifier__price_category_code__networkpricingcomponent__delivery_price') ),
            When(icp_identifier__price_category_code__networkpricingcomponent__fixed_variable='V', then=F('unit_quantity') * F('icp_identifier__price_category_code__networkpricingcomponent__delivery_price') ),
            output_field=DecimalField(),
        ),
    )

    qs.order_by(*fields,)

    df = pd.DataFrame(list(qs))

    if len(df) > 0:
        for i, val in enumerate(df.columns.values):
            col_name = val[max(0,val.rfind('__')):].replace('__','')
            df.columns.values[i] = col_name

        # Setting up columns
        qs = RegisterContentCodes.objects.all().distinct()
        qs = qs.values_list(*['code_value'], flat=True)
        REGISTER_CONTENT_CODES = list(qs)
        df['rcc'] = df.apply(lambda x: [ext for ext in REGISTER_CONTENT_CODES if x['rcc_period'].startswith(ext)][0] if x['fixed_variable']=='V' else None, axis=1)
        df['period'] = df.apply(lambda x: [min(int(x['rcc_period'].strip(ext) or 25), 24) for ext in REGISTER_CONTENT_CODES if x['rcc_period'].startswith(ext)][0] if x['fixed_variable']=='V' else '', axis=1)
        df['report_month'] = pd.to_datetime(df['end_date']).dt.strftime('%Y%m')
        df['consumer_no'] = df['customer_no']
        df['price_component_code'] = df.apply(lambda x: str(x.price_component_code), axis=1)
        df.insert(0, 'detail_record_type', value='DET')
        df.insert(3, 'price_cat_code', value='')
        df.insert(9, 'spare', value='')
        df.insert(20, 'invoice_date', value='')
        df.insert(21, 'invoice_no', value='')

        meter_read_values = {'A':'RD', 'E':'ES'}
        df['reading_type'].replace(meter_read_values, inplace=True)
        print(df.columns)
        
        cols = ['detail_record_type',
            'icp_identifier',
            'start_date',
            'end_date',
            'price_category_code',
            'uom',
            'unit_quantity',
            'reading_type',
            'rgst_poc',
            'network',
            'spare',
            'price_component_code',
            'delivery_price',
            'fixed_variable',
            'chargeable_days',
            'network_charge',
            'rcc',
            'period',
            'report_month',
            'customer_no',
            'consumer_no',
            'invoice_date',
            'invoice_no',
            'energy_flow_direction',
            ]

        df = df[cols]
        cols_clean = ['uom']
        for c in cols_clean:
            df.loc[df.fixed_variable == 'F', c] = 'CON'

        cols_clean = ['reading_type', 'energy_flow_direction']
        for c in cols_clean:
            df.loc[df.fixed_variable == 'F', c] = ''
    
        cols_clean = ['chargeable_days']
        for c in cols_clean:
            df.loc[df.fixed_variable == 'V', c] = ''

        # Will have duplicated rows for each meter channel. Drop rows where there is no network charge (eg INJT, UN channel for CN charges etc.). Then remove any duplicates.
        df = df.dropna(subset = ['network_charge']).drop_duplicates()
        df = df.set_index(list(df.iloc[:,:3].columns))
    
    else:
        df = pd.DataFrame(columns=[f.name for f in EIEP1._meta.get_fields()][1:])

    return df

def s_eiep3(billing_month, billing_year, network):

    fields = [
        'icp_identifier',
        'channel_number',
        'reading_type',
        'from_datetime',
        'interval_number',
        'energy_flow_direction',
    ]

    # query dataset for billing month and network
    qs = HalfHourReads.objects.filter(
        from_datetime__year=billing_year,
        from_datetime__month=billing_month,
        icp_identifier__price_category_code__network=network,
        )

    # Construct data frame
    qs = qs.values(*fields,)
    qs = qs.annotate(
        active_energy=Sum('consumption_value', filter=Q(uom='KWH')),
        reactive_energy=Sum('consumption_value', filter=Q(uom='KVARH')),
        apparent_energy=Sum('consumption_value', filter=Q(uom='KVAH')),
        )

    qs.order_by(*fields,)

    df = pd.DataFrame(list(qs))

    if len(df) > 0:
        # Setting up columns
        meter_read_values = {'A':'F', 'E':'E'}
        df['reading_type'].replace(meter_read_values, inplace=True)
        df['from_datetime'] = pd.to_datetime(df['from_datetime']).dt.strftime('%Y-%m-%d')
        df.insert(0, 'detail_record_type', value='DET')
        df['data_stream_type'] = None

        cols = ['detail_record_type',
            'icp_identifier',
            'channel_number',
            'reading_type',
            'from_datetime',
            'interval_number',
            'active_energy',
            'reactive_energy',
            'apparent_energy',
            'energy_flow_direction',
            'data_stream_type',
            ]

        df = df[cols]
        
        df = df.set_index(list(df.iloc[:,:5].columns))
    else:
        df = pd.DataFrame(columns=[f.name for f in EIEP3._meta.get_fields()][1:])

    return df

def s_eiep4(billing_month, billing_year, network, file_status='I'):

    fields = [
                'icp_identifier',
                'customer_profile__customer_name',
                'customer_profile__customer_title',
                'customer_profile__customer_firstname',
                'customer_profile__customer_lastname',
                
                'customer_profile__phone',
                'customer_profile__mobile',
                'customer_profile__email',

                'address_unit',
                'address_number',
                'address_street',
                'address_suburb',
                'address_town',
                'address_postcode',
                'address_region',

                'customer_profile__customer_no',

                'start_date',
                'finalled_date',
                'medically_dependent_customer',
                'medical_restriction_type',
            ]

    cols = [
        'detail_record_type',
        'icp_identifier',
        'customer_name',
        'customer_profile__phone',
        'phone_number_work',
        'customer_profile__mobile',
        'phone_number_fax',
        'customer_profile__email',
        'postal_free_form',
        'address_unit',
        'address_number',
        'address_street',
        'postal_box',
        'address_suburb',
        'address_region',
        'address_postcode',
        'postal_address_country',
        'start_date',
        'medically_dependent_customer',
        'medical_restriction_type',
        'customer_profile__customer_no',
        'consumer_no',
        'customer_profile__customer_title',
        'customer_profile__customer_lastname',
        'customer_profile__customer_firstname',
        'finalled_date',
        'consumption_month',]

    if file_status=='X':
        # All customer changes (new, finalled) during billing month
        qs_inc = Customers.objects.filter(
            Q(network = network),
            Q(start_date__year=billing_year,start_date__month=billing_month) | Q(finalled_date__year = billing_year, finalled_date__month = billing_month),
        )
        # Construct data frame for incremental records
        qs_inc = qs_inc.values(*fields,)
        qs_inc.order_by(*fields,)
        inc = pd.DataFrame(list(qs_inc))

        if len(inc) > 0:
            inc['customer_name'] = inc.apply(lambda x: (x['customer_profile__customer_firstname'] + ' ' + x['customer_profile__customer_lastname']).str.strip() if x['customer_profile__customer_name']==None else x['customer_profile__customer_name'], axis=1)

            inc.insert(0, 'detail_record_type', value='DET')
            inc.insert(0, 'phone_number_work', value='')
            inc.insert(0, 'phone_number_fax', value='')
            inc.insert(0, 'postal_free_form', value='')
            inc.insert(0, 'postal_box', value='')
            inc.insert(0, 'postal_address_country', value='New Zealand')
            inc.insert(0, 'consumer_no', value='')
            inc = inc.assign(consumption_month=(str(billing_month).zfill(2) + '/' + str(billing_year).zfill(2)))

            df = inc[cols]
        else:
            df = pd.DataFrame(columns=cols)

    elif (file_status=='I') or (file_status=='R'):
        # All active customers during billing month
        som_date = datetime(billing_year, billing_month, 1).date()
        eom_date = datetime(billing_year, billing_month, calendar.monthrange(billing_year, billing_month)[1]).date()
        qs_replace = Customers.objects.filter(
            Q(start_date__lte = eom_date,
            network = network),
            Q(finalled_date = None) | Q(finalled_date__gte = som_date),
        )
        # Construct dataframe for replacement records
        qs_replace = qs_replace.values(*fields,)
        qs_replace.order_by(*fields,)
        replace = pd.DataFrame(list(qs_replace))

        if len(replace) > 0:
            replace['customer_name'] = replace.apply(lambda x: (x['customer_profile__customer_firstname'] + ' ' + x['customer_profile__customer_lastname']).strip() if x['customer_profile__customer_name']==None else x['customer_profile__customer_name'], axis=1)

            replace.insert(0, 'detail_record_type', value='DET')
            replace.insert(0, 'phone_number_work', value='')
            replace.insert(0, 'phone_number_fax', value='')
            replace.insert(0, 'postal_free_form', value='')
            replace.insert(0, 'postal_box', value='')
            replace.insert(0, 'postal_address_country', value='New Zealand')
            replace.insert(0, 'consumer_no', value='')
            replace = replace.assign(consumption_month=(str(billing_month).zfill(2) + '/' + str(billing_year).zfill(2)))

            df = replace[cols]
        else:
            df = pd.DataFrame(columns=cols)

    return df