import pandas as pd
import customers.models
from datetime import date, datetime
from django.db.models import Sum, Count
import csv

from io import BytesIO
from io import StringIO

from utils.credentials import *

# RM: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
host = 'ftp-x.ihub-services.net'
user = 'thethreetasters_u'
pw = 'gQdHxNvs5EFM5n5ndmlZ'
port = 6022

known_hosts = hostkey(host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_file)

s3 = boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
cnopts = pysftp.CnOpts(known_hosts)

def add_header(trader, process_identifier, data, ref, recipient='NZRM'):
    data = data.values.tolist()
    ts = datetime.now()
    hdr = ['HDR', process_identifier, trader, recipient, ts.strftime("%d/%m/%Y"),
            ts.strftime('%H:%M:%S'), 'TPR', len(data), ref]
    data.insert(0, hdr)
    return data, ts

def upload(data, s_filename, host, user, pw, port, sftp_dir='torm'):
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, sftp_dir + '/' + s_filename)


# RECONCILIATION METHODS
def s_hhrvols(billing_month, billing_year):

    fields = ['icp_identifier__poc',
        'icp_identifier__price_category_code__network',
        'icp_identifier__rec_type',
        'icp_identifier__profiles',
        'icp_identifier__loss_category_code',
        'energy_flow_direction',
        'icp_identifier__dedicated_nsp',
        'from_datetime',
        'interval_number',
    ]

    qs = customers.models.HalfHourReads.objects.filter(from_datetime__year=billing_year, from_datetime__month=billing_month)
    qs = qs.values(*fields)      # note * unpacks arguements from list, ** unpacks a dict
    qs = qs.annotate(total=Sum('consumption_value'))
    df = pd.DataFrame(list(qs), dtype=str)

    df.iloc[:,-1] = pd.to_numeric(df.iloc[:,-1])
    df.iloc[:,-2] = df.iloc[:,-2].astype(int)
    df.iloc[:,-3] = pd.to_datetime(df.iloc[:,-3]).apply(lambda x: x.date())

    df = df.pivot_table(index=fields[:-1],
        columns=['interval_number'], values='total', fill_value=0)
    df.reset_index(inplace=True)
    
    df.insert(3, 'trader', trader)
    df['checksum'] = df.iloc[:,9:].sum(axis=1)

    df = df.set_index(list(df.iloc[:,:8].columns))

    return df


def s_icpdays(billing_month, billing_year):

    fields = ['icp_identifier__poc',
        'icp_identifier__price_category_code__network',
        'icp_identifier__submission_type',
        'from_datetime__day',
    ]

    qs = customers.models.HalfHourReads.objects.filter(from_datetime__year=billing_year, from_datetime__month=billing_month)
    qs = qs.values(*fields).distinct()      # note * unpacks arguements from list, ** unpacks a dict
    df = pd.DataFrame(list(qs), dtype=str)
    
    icp_days = df.groupby(fields[:-1])['from_datetime__day'].nunique()
    df.drop(['from_datetime__day'], axis= 1, inplace=True)
    df.drop_duplicates(inplace=True)
    df['icp_days'] = list(icp_days)

    df.iloc[:,-1] = pd.to_numeric(df.iloc[:,-1])

    df.insert(2, 'consumption_period', str(billing_month).zfill(2) + '/' + str(billing_year))
    df.insert(4, 'trader', trader)
    
    df = df.set_index(list(df.iloc[:,:4].columns))

    return df


def s_billed(billing_month, billing_year):

    fields = ['icp_identifier__poc',
        'icp_identifier__price_category_code__network',
    ]

    qs = customers.models.HalfHourReads.objects.filter(from_datetime__year=billing_year, from_datetime__month=billing_month)
    qs = qs.values(*fields)       # note * unpacks arguements from list, ** unpacks a dict
    qs = qs.annotate(total=Sum('consumption_value'))
    df = pd.DataFrame(list(qs), dtype=str)
    
    df.iloc[:,-1] = pd.to_numeric(df.iloc[:,-1])

    df.insert(2, 'consumption_period', str(billing_month).zfill(2) + '/' + str(billing_year))
    df.insert(3, 'trader', trader)
    
    df = df.set_index(list(df.iloc[:,:3].columns))

    return df


def s_hhraggr(billing_month, billing_year):

    fields = ['icp_identifier__icp_identifier',
        'icp_identifier__poc',
        'icp_identifier__price_category_code__network',
        'energy_flow_direction',
    ]

    qs = customers.models.HalfHourReads.objects.filter(from_datetime__year=billing_year, from_datetime__month=billing_month)
    qs = qs.values(*fields)       # note * unpacks arguements from list, ** unpacks a dict
    qs = qs.annotate(total=Sum('consumption_value'))
    df = pd.DataFrame(list(qs), dtype=str)
    
    df.iloc[:,-1] = pd.to_numeric(df.iloc[:,-1])

    df.insert(0, 'trader', trader)
    df.insert(1, 'consumption_period', str(billing_month).zfill(2) + '/' + str(billing_year))
    
    df = df.set_index(list(df.iloc[:,:5].columns))

    return df