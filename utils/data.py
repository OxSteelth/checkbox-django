import pandas as pd
import numpy as np
import datetime

import customers.models

import zipfile as zipfile

import xml.etree.ElementTree as et

import os
from io import BytesIO
from io import StringIO
from stat import S_ISDIR, S_ISREG

import utils.credentials

# SET UP CREDENTIALS FOR S3 AND SFTP SERVER
s3 = utils.credentials.boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
s3_resource = utils.credentials.boto3.resource('s3')
cnopts = utils.credentials.pysftp.CnOpts(utils.credentials.known_hosts)

def get_r_portable(ls, sftp, remotedir, key, bucket):
    for entry in sftp.listdir_attr(remotedir):
        remotepath = remotedir + "/" + entry.filename
        mode = entry.st_mode
        timestamp = datetime.datetime.fromtimestamp(entry.st_mtime).strftime('%Y-%m-%dT%H:%M:%S%z')
        if S_ISDIR(mode):
            get_r_portable(ls, sftp, remotepath, key, bucket)
        elif S_ISREG(mode):
            # Store file to memory and upload to S3 bucket
            flo = BytesIO()
            sftp.getfo(remotepath, flo)
            # All files are zipped by default with only one file
            if zipfile.is_zipfile(flo):
                z = zipfile.ZipFile(flo)
                for file in z.namelist():
                    filename = z.getinfo(file).filename
                    ls.append([timestamp,filename,remotepath])
                    flo.seek(0)
                    s3.upload_fileobj(z.open(file), bucket, key + '/'+ filename)
            else:
                filename = os.path.basename(remotepath)
                ls.append([timestamp,filename,remotepath])
                flo.seek(0)
                s3.upload_fileobj(flo, bucket, key + '/' + filename)
    return ls

def get_data(ls, remotepath, key, bucket=utils.credentials.bucket):
    cnopts = utils.credentials.pysftp.CnOpts()    
    with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
        password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
        ls = get_r_portable(ls, sftp, remotepath, key, bucket)
    return ls

def delete_file(file_path):
    # Delete file on SFTP server when uploaded to S3 bucket
    cnopts = utils.credentials.pysftp.CnOpts()    
    with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
        password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
        sftp.remove(file_path)
        print(file_path + " has been removed from the server")

def move_file(f, from_bucket, from_key, to_bucket, to_key):
    # moves files from one key to another in s3
    s3_resource.Bucket(to_bucket).Object(to_key + '/' + f).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f)
    s3_resource.Bucket(from_bucket).Object(from_key + '/' + f).delete()


# Process data for entry for HHR
def gethhr(file, bucket=utils.credentials.bucket, key='validate'):
    csv_obj = s3.get_object(Bucket=bucket, Key=key + '/' + file)
    body = csv_obj['Body']
    csv_string = body.read().decode('utf-8')
    # header
    header = pd.read_csv(StringIO(csv_string), nrows=0, header=0, engine='python')
    row = pd.Series(header.columns)
    header = pd.DataFrame()
    header = header.append(row, ignore_index=True)
    file_type = header.iloc[0,0]
    # row data
    df = pd.read_csv(StringIO(csv_string), skiprows=1, skipfooter=1, header=None, engine='python', parse_dates=[7,8])
    # footer (end of day line)
    df_eodl = pd.read_csv(StringIO(csv_string), skiprows=len(df)+1, header=None, engine='python', parse_dates=[8])
    return df, df_eodl, file_type

# Validation steps for HHR files

def valid_hhr_values(df, df_f, file_type):

    # Checks data for common errors
    check_intval = any([(len(df) % 46)==0, (len(df) % 48)==0, (len(df) % 50)==0])            # checks for 46/48/50 intervals
    check_miss = all([x !='' for x in df.consumption_value])                                 # checks for missing data
    check_negs = all([x > 0 for x in df.consumption_value])                                  # checks for negative values

    return check_intval, check_miss, check_negs

def valid_hhr_dates(df, df_f, file_type):

    # checks all are valid dates / will be also caught through import process to model
    valid_dates = all([x.strftime('%d-%m-%Y')==datetime.datetime(year=x.year,month=x.month,day=x.day).strftime('%d-%m-%Y') \
        for x in df.from_datetime])             # checks for valid dates
    valid_time = all([x.strftime('%H:%M:%S')==datetime.time(hour=x.hour,minute=x.minute,second=x.second).strftime('%H:%M:%S') \
        for x in df.from_datetime])             # checks for valid times
    
    return valid_dates, valid_time

def valid_hhr_prevflow(df, df_f, file_type, bypass=False, tolerance=1, offset=-1):

    # Check HHR against previous flow patterns, calculate sum of squares
    off_set = offset  # previous day=-1
    dt = [(x + pd.DateOffset(off_set)) for x in df.from_datetime]

    qs = customers.models.HHR.objects.filter(
        icp_identifier__icp_identifier__in=df['icp_identifier'].tolist(),
        meter_serial_number__in=df['meter_serial_number'].tolist(),
        channel_number__in=df['channel_number'].tolist(),
        energy_flow_direction__in=df['energy_flow_direction'].tolist(),
        from_datetime__in=dt,
        ).order_by('icp_identifier','meter_serial_number','channel_number','energy_flow_direction','from_datetime')

    if len(qs)==0:
        check_rss = bypass   # no previous data, 'bypass=True' skips this function

    else:
        df['prev'] = qs.values_list('consumption_value',flat=True)
        cols = ['consumption_value','prev']
        df[cols] = df[cols].apply(pd.to_numeric)
        df['delta'] = (df['consumption_value'] - df['prev'])**2

        check_rss = df.delta.sum() <= tolerance

    return check_rss

def valid_hhr_monotonic(df, df_f, file_type, bypass=False, offset=-1):

    # check if end of row line is monotonically increasing
    off_set = offset  # previous day=-1
    dt = [(x + pd.DateOffset(off_set)) for x in df_f.channel_total_at_datetime]

    qs = customers.models.HHREODL.objects.filter(
        icp_identifier__icp_identifier__in=df_f['icp_identifier'].tolist(),
        meter_serial_number__in=df_f['meter_serial_number'].tolist(),
        channel_number__in=df_f['channel_number'].tolist(),
        energy_flow_direction__in=df_f['energy_flow_direction'].tolist(),
        channel_total_at_datetime__in=dt,
        ).order_by('icp_identifier','meter_serial_number','channel_number','energy_flow_direction','channel_total_at_datetime')

    if len(qs)==0:
        # no previous data, 'bypass=True' skips this function
        check_mi = bypass    
        check_daysum = bypass

    else:
        # check values are monotonically increasing
        df_f['prev_read'] = qs.values_list('channel_total_read',flat=True)
        df_f['check_mi'] = df_f['channel_total_read'] >= df_f['prev_read']
        check_mi = all(df_f['check_mi'])

        # midnight reads consistent with sum of day's trading periods, 
        index_list = ['icp_identifier',
            'meter_serial_number',
            'channel_number',
            'energy_flow_direction',
            df['from_datetime'].dt.strftime('%d-%m-%Y')
            ]

        values = df.groupby(index_list)['consumption_value'].sum()

        cols = index_list[:4]

        df_f = df_f.merge(values, on=cols, how='left')
        df_f.columns = [*df_f.columns[:-1], 'sumofday']

        cols = ['prev_read','sumofday','channel_total_read']
        df_f[cols] = df_f[cols].apply(pd.to_numeric)
        df_f['check_daysum'] = (round(((df_f['prev_read'] + df_f['sumofday']) - df_f['channel_total_read']))==0)
    
        check_daysum = all(df_f['check_daysum'])

    return check_mi, check_daysum

# RR data from XML files
def parse_XML(xml_file, df_cols):
    xtree = et.parse(xml_file)
    xroot = xtree.getroot()
    # VALUE column is added to the end of the table
    df = pd.DataFrame()
    for col in df_cols:
        rows = []
        for node in xroot.iter(col):
            rows.append(node.attrib)
            if col == 'RESPONSE':
                len_response = len(rows[0])
        df = pd.concat([df, pd.DataFrame(rows)], axis=1)

    rows = []
    for node in xroot:
        for child in node.iter('READINGS'):
            for infant in child.iter('READING'):
                rows.append(infant.findtext("VALUE"))
    df = pd.concat([df, pd.DataFrame(rows, columns=["VALUE"])], axis=1)

    df.iloc[:,:len_response] = df.iloc[:,:len_response].fillna(method='ffill',axis=0)

    return df

def getrr(file, bucket=utils.credentials.bucket, key='validate'):
    df_cols = ["RESPONSE", "ICP", "METER", "READING"]
    xml_obj = s3.get_object(Bucket=bucket, Key=key + '/' + file)
    body = xml_obj['Body']
    # parse XML file
    df = parse_XML(body, df_cols)
    # injest data
    df_output = df
    df.iloc[:,4] = pd.to_datetime(df_output.iloc[:,4])
    df.iloc[:,5] = pd.to_datetime(df_output.iloc[:,5])
    df.iloc[:,14] = pd.to_datetime(df_output.iloc[:,14])
    df.iloc[:,15] = pd.to_datetime(df_output.iloc[:,15])

    return df

# Validation steps for RR files

def valid_rr_values(df):
    
    # Checks data for common errors
    cols = ['NOREADCOUNT','VALUE']
    df[cols] = df[cols].apply(pd.to_numeric)
    
    check_noreads = all([x == 0 for x in df.NOREADCOUNT])
    check_miss = all([x != '' for x in df.VALUE])           # checks for missing data
    check_negs = all([x > 0 for x in df.VALUE])             # checks for negative values

    valid_dates_1 = all([x.strftime('%d-%m-%Y')==datetime.datetime(year=x.year,month=x.month,day=x.day).strftime('%d-%m-%Y') \
        for x in df.TRD])
    valid_dates_2 = all([x.strftime('%d-%m-%Y')==datetime.datetime(year=x.year,month=x.month,day=x.day).strftime('%d-%m-%Y') \
        for x in df.RUNDATE])
    valid_dates_3 = all([x.strftime('%d-%m-%Y')==datetime.datetime(year=x.year,month=x.month,day=x.day).strftime('%d-%m-%Y') \
        for x in df.TIMESTAMP])
    valid_dates_4 = all([x.strftime('%d-%m-%Y')==datetime.datetime(year=x.year,month=x.month,day=x.day).strftime('%d-%m-%Y') \
        for x in df.STOPTIME])

    dates = [valid_dates_1,valid_dates_2,valid_dates_3,valid_dates_4]
    valid_dates = all(dates)

    return check_noreads, check_miss, check_negs, valid_dates


def valid_rr_monotonic(df, bypass=False, offset=-1):

    # check if values are monotonically increasing
    off_set = offset  # previous day=-1
    dt = [(x + pd.DateOffset(off_set)) for x in df.STOPTIME]

    qs = customers.models.RR.objects.filter(
        icp_identifier__icp_identifier__in=df['ID'].tolist(),
        meter_serial_number__in=df['SERIAL'].tolist(),
        register_number__in=df['REGISTERNUMBER'].tolist(),
        energy_flow_direction__in=df['ENERGYFLOW'].tolist(),
        stoptime__in=dt,
        ).order_by('icp_identifier','meter_serial_number','register_number','energy_flow_direction','stoptime')

    if len(qs)==0:
        check_mi = bypass    # no previous data, 'bypass=True' skips this function

    else:
        df['prev_read'] = qs.values_list('value',flat=True)
        
        cols = ['prev_read','VALUE']
        df[cols] = df[cols].apply(pd.to_numeric)
        
        df['check_mi'] = df['VALUE'] >= df['prev_read']
        check_mi = all(df['check_mi'])
        
    return check_mi