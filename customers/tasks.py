from mysite.celery import app
from customers.models import *
from customers.resource import *
from django.conf import settings
import pandas as pd
from tablib import Dataset

from django.db import connection
from utils.inputs.data import *
from utils.inputs.credentials import *
from utils.inputs.xerorequests import *

# GET MEP EVENT FILES
@app.task
def mtrx_events():
    task_result = {}

    ls_assets, ls_deployment, ls_events, ls_eventservices, ls_loadprofile, ls_reads = \
    [], [], [], [], [], []

    key = 'events/ihub'

    try:
        host=host_mtrx
        user=user_mtrx
        pw=pw_mtrx
        port=port_mtrx

        ls_assets = getfiles(
            ls=ls_assets,
            host=host,user=user,pw=pw,port=port,                    
            remotepath='/OUT/Assets', key=key
            )
        ls_deployment = getfiles(
            ls=ls_deployment,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Deployment', key=key
            )
        ls_events = getfiles(
            ls=ls_events,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Events', key=key
            )
        ls_eventservices = getfiles(
            ls=ls_eventservices,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/EventServices', key=key
            )
        ls_loadprofile = getfiles(
            ls=ls_loadprofile,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/LoadProfile', key=key
            )
        ls_reads = getfiles(
            ls=ls_reads,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Reads', key=key
            )

        files = len(ls_assets) + len(ls_deployment) + len(ls_events) + len(ls_eventservices) + len(ls_loadprofile) + len(ls_reads)
        task_result['Result'] = [str(files) + ' files have been added']
        
        ls = [ls_assets,ls_deployment,ls_events,ls_eventservices,ls_loadprofile,ls_reads]

        if ls:
            for i in ls:
                for ts, file, remotepath in i:

                    # record action in notifications
                    if EventNotifications.objects.filter(date_received=ts,filepath=key,filename=file).count()!=0:
                        print('Entry already in dataset')
                    else:
                        addrow = EventNotifications(
                                date_received=ts,
                                filepath=key,
                                filename=file)
                        addrow.save()

                    # turn back on after checking with IntelliHub
                    sftp_deletefile(remotepath,host=host_mtrx,user=user_mtrx,pw=pw_mtrx,port=port_mtrx)

    except Exception as e:
        task_result['Result'] = ['Failed to process' + str(e)]
        raise

    return task_result

@app.task
def ihub_events():
    task_result = {}

    ls_events = []

    key = 'events/ihub'

    try:
        host=host_ihub
        user=user_ihub
        pw=pw_ihub
        port=port_ihub

        ls_events = getfiles(
            ls=ls_events,
            host=host,user=user,pw=pw,port=port,
            remotepath='/v4/Event', key=key
            )

        files = len(ls_events)
        task_result['Result'] = [str(files) + ' files have been added']
        
        ls = [ls_events]

        if ls:
            for i in ls:
                for ts, file, remotepath in i:

                    # record action in notifications
                    if EventNotifications.objects.filter(date_received=ts,filepath=key,filename=file).count()!=0:
                        print('Entry already in dataset')
                    else:
                        addrow = EventNotifications(
                                date_received=ts,
                                filepath=key,
                                filename=file)
                        addrow.save()

                    # turn back on after checking with IntelliHub
                    sftp_deletefile(remotepath,host=host_ihub,user=user_ihub,pw=pw_ihub,port=port_ihub)

    except Exception as e:
        task_result['Result'] = ['Failed to process' + str(e)]
        raise

    return task_result

@app.task
def vect_events():
    task_result = {}
    ls_events = []
    key = 'events/vect'

    try:
        host=host_vect
        user=user_vect
        pw=pw_vect
        port=port_vect

        ls_events = getfiles(
            ls=ls_events,
            host=host,user=user,pw=pw,port=port,
            remotepath='/SFTP/Events', key=key,
            )

        files = len(ls_events)
        task_result['Result'] = [str(files) + ' files have been added']
        
        ls = [ls_events]

        if ls:
            for i in ls:
                for ts, file, remotepath in i:
                    # delete file from SFTP
                    sftp_deletefile(remotepath,host=host_vect,user=user_vect,pw=pw_vect,port=port_vect)
                    # scan through new files in s3
                    if file[-4:]!='.md5':
                        # Get content from file
                        csv_obj = s3.get_object(Bucket=bucket, Key=key + '/' + file)
                        body = csv_obj['Body']
                        csv_string = body.read().decode('utf-8')
                        # Store as df
                        df = pd.read_csv(StringIO(csv_string), engine='python')
                        # Delete if no content in file
                        if ('EVENTSUMMARY' in file and len(df)==1) or (len(df)==0):
                            s3_deletefile(file, from_bucket=bucket, from_key=key)
                            task_result[file] = ['No data to parse from file']
                        elif ('EVENTSUMMARY' in file and len(df)!=1) or (len(df)!=0):
                            # record action in notifications
                            addrow = EventNotifications(
                                date_received=ts,
                                filepath=key,
                                filename=file)
                            addrow.save()

    except Exception as e:
        task_result['Result'] = ['Failed to process' + e]
        raise

    return task_result

# GET READS FROM SFTP SERVER(S)
@app.task
def mtrx_reads():
    task_result = {}
    ls_hourhourreads = []
    ls_registerreads = []
    host, user, pw, port = host_mtrx, user_mtrx, pw_mtrx, port_mtrx

    # Get raw HHR data files and save to s3 bucket
    ls_hourhourreads = getfiles(ls=ls_hourhourreads,host=host,user=user,pw=pw,port=port,
        remotepath='/OUT/HHR', key='validate/hhr/ihub')

    for ts, file, remotepath in ls_hourhourreads:
        sftp_deletefile(remotepath,host=host,user=user,pw=pw,port=port)

    # Get raw RR data files and save to s3 bucket
    ls_registerreads = getfiles(ls=ls_registerreads,host=host,user=user,pw=pw,port=port,
        remotepath='/OUT/RR', key='validate/rr/ihub')
    
    for ts, file, remotepath in ls_registerreads:
        sftp_deletefile(remotepath,host=host,user=user,pw=pw,port=port)

    # Summary of task
    files = len(ls_hourhourreads) + len(ls_registerreads)
    task_result['Result'] = [str(files) + ' file(s) added']

    return task_result

@app.task
def ihub_reads():
    task_result = {}
    ls_hourhourreads = []
    ls_registerreads = []
    host, user, pw, port = host_ihub, user_ihub, pw_ihub, port_ihub

    # Get raw HHR data files and save to s3 bucket
    ls_hourhourreads = getfiles(ls=ls_hourhourreads,host=host,user=user,pw=pw,port=port,
        remotepath='/v4/HHR', key='validate/hhr/ihub')

    for ts, file, remotepath in ls_hourhourreads:
        sftp_deletefile(remotepath,host=host,user=user,pw=pw,port=port)

    # Get raw RR data files and save to s3 bucket
    ls_registerreads = getfiles(ls=ls_registerreads,host=host,user=user,pw=pw,port=port,
        remotepath='/v4/RR', key='validate/rr/ihub')
    
    for ts, file, remotepath in ls_registerreads:
        sftp_deletefile(remotepath,host=host,user=user,pw=pw,port=port)

    # Summary of task
    files = len(ls_hourhourreads) + len(ls_registerreads)
    task_result['Result'] = [str(files) + ' file(s) added']

    return task_result

@app.task
def vect_reads():
    task_result = {}
    ls_hourhourreads = []
    ls_registerreads = []
    host, user, pw, port = host_vect, user_vect, pw_vect, port_vect

    # Get raw HHR data files and save to s3 bucket
    ls_hourhourreads = getfiles(ls=ls_hourhourreads,host=host,user=user,pw=pw,port=port,
        remotepath='/SFTP/HERM/Bulk', key='validate/hhr/vect')

    for ts, file, remotepath in ls_hourhourreads:
        sftp_deletefile(remotepath,host=host,user=user,pw=pw,port=port)

    # Get raw RR data files and save to s3 bucket
    ls_registerreads = getfiles(ls=ls_registerreads,host=host,user=user,pw=pw,port=port,
        remotepath='/SFTP/DailyRegisterRead', key='validate/rr/vect')
    
    for ts, file, remotepath in ls_registerreads:
        sftp_deletefile(remotepath,host=host,user=user,pw=pw,port=port)

    # Summary of task
    files = len(ls_hourhourreads) + len(ls_registerreads)
    task_result['Result'] = [str(files) + ' file(s) added']

    return task_result


# UPLOAD HHR/RRs TO DATABASE
@app.task
def mtrx_hhr(from_key='validate/hhr/ihub', to_key='archive/hhr/ihub'):
    
    task_result = {}
    
    s3 = boto3.client('s3')
    paginator = s3.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=bucket, Prefix=from_key)

    filenames = []
    for result in pages:
        if 'Contents' in result:
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]	# uses '/' as separator for items in list
                if files!='': filenames.append(files)
        else:
            task_result['Result'] = ['No files found']

    if filenames!=[]:
            
        for f in filenames:
            # Get content
            csv_obj = s3.get_object(Bucket=bucket, Key=from_key + '/' + f)
            body = csv_obj['Body']
            csv_string = body.read().decode('utf-8')
            # File description
            hdr = StringIO(csv_string).read().split('\n')[0].split(',')
            fileType = hdr[0]
            if f not in task_result:
                task_result[f] = list()
            task_result[f].append({'Header': hdr})
            # Split rows between HHR and midnight reads
            cols = [i for i in range(0,14)]

            df_hhr = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, names=cols, engine='python', parse_dates=[7,8])
            df_hhr = df_hhr[df_hhr[6]!='ED']
            df_hhr.dropna(axis=1, subset=[13,], how='all', inplace=True)
            df_hhr.columns = [f.name for f in HalfHourReads._meta.get_fields() if f.name not in ['id','filepath', 'filename']]

            # Replaces 'from_datetime' and 'to_datetime' with consistent DST datetimes
            df_hhr['from_datetime'] = df_hhr.apply(lambda x: pd.Timestamp(x['from_datetime'].date(), tz=settings.TIME_ZONE) + pd.to_timedelta((int(x.interval_number) - 1) * 30 * 60, unit='S'), axis=1)
            df_hhr['to_datetime'] = df_hhr.apply(lambda x: pd.Timestamp(x['from_datetime'].date(), tz=settings.TIME_ZONE) + pd.to_timedelta(int(x.interval_number) * 30 * 60 - 1, unit='S'), axis=1)
            # End
            task_result_1 = hhrreads(data_input=df_hhr, filepath=to_key, filename=f, raise_errors=True)

            df_mr = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, names=cols, engine='python', parse_dates=[8])
            df_mr = df_mr[df_mr[6]=='ED']
            df_mr.columns = [f.name for f in MidnightReads._meta.get_fields() if f.name not in ['id','filepath', 'filename']]
            df_mr['from_datetime'] = None

            task_result_2 = midnightreads(data_input=df_mr, filepath=to_key, filename=f, raise_errors=True)
            
            task_result[f].append([{'HalfHourReads' : task_result_1}, {'MidnightReads' : task_result_2}])

            move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)

    return task_result

@app.task
def mtrx_rr(from_key='validate/rr/ihub', to_key='archive/rr/ihub'):
    
    task_result = {}
    s3 = boto3.client('s3')
    paginator = s3.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=bucket, Prefix=from_key)

    filenames = []
    for result in pages:
        if 'Contents' in result:
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]	# uses '/' as separator for items in list
                if files!='': filenames.append(files)
        else:
            task_result['Result'] = ['No files found']
    
    if filenames!=[]:
        for f in filenames:

            df_cols = ["RESPONSE", "ICP", "METER", "READING"]
            xml_obj = s3.get_object(Bucket=bucket, Key=from_key + '/' + f)
            body = xml_obj['Body']
            # parse XML file
            df = parse_XML(body, df_cols)
            # injest data
            df_output = df
            df.iloc[:,4] = pd.to_datetime(df_output.iloc[:,4])
            df.iloc[:,5] = pd.to_datetime(df_output.iloc[:,5])
            df.iloc[:,14] = pd.to_datetime(df_output.iloc[:,14])
            df.iloc[:,15] = pd.to_datetime(df_output.iloc[:,15])
            df = df.iloc[:,12:]

            # Remove all missing rows 'NR' no reads
            df.columns = [f.name for f in RegisterReads._meta.get_fields() if f.name not in ['id','filepath','filename']]
            df['value'] = df.apply(lambda x: None if x['value']=='NR' else x['value'], axis=1)
            df = df[df['value'].notna()]
            df = df.round({'value': 4})
            # Upload to database
            task_result_append = registerreads(data_input=df, filepath=to_key, filename=f, raise_errors=True)

            task_result[f] = {'RegisterReads' : task_result_append}

            move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)

    return task_result

@app.task
def vect_hhr(from_key='validate/hhr/vect', to_key='archive/hhr/vect'):
    
    task_result = {}
    s3 = boto3.client('s3')
    paginator = s3.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=bucket, Prefix=from_key)

    filenames = []
    for result in pages:
        if 'Contents' in result:
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]	# uses '/' as separator for items in list
                if files!='': filenames.append(files)
        else:
            task_result['Result'] = ['No files found']

    if filenames!=[]:
        filenames = [f for f in filenames if f.endswith('.new')]

        for f in filenames:
            # Get content
            csv_obj = s3.get_object(Bucket=bucket, Key=from_key + '/' + f)
            body = csv_obj['Body']
            csv_string = body.read().decode('utf-8')
            # File description
            hdr = StringIO(csv_string).read().split('\n')[0].split(',')
            fileType = hdr[0]
            dataSource = hdr[2]
            rowCount = hdr[5]
            if f not in task_result:
                task_result[f] = list()
            task_result[f].append({'Header': hdr})
            if int(rowCount)<=0:
                s3_deletefile(f, from_bucket=bucket, from_key=from_key)
                task_result[f].append({'rowCount' : 'No data to parse from file'})
            elif int(rowCount)>0:
                # NGCM Standard HERM V1
                if dataSource=='AMS':
                    # Half hour reads
                    df = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, engine='python')
                    d_cols=[1,7,8]
                    df.drop(labels=d_cols, axis=1, inplace=True)  # split off midnight reads / # drop MEP meter asset number
                    df = df.melt(id_vars=[x for x in range(0,9) if x not in d_cols], var_name='interval_number', value_name='consumption_value')
                    z = dict(zip(range(9,59), range(1,51)))
                    df['interval_number'] = df['interval_number'].map(z)
                    df.sort_values(by=[x for x in range(0,9) if x not in d_cols] + ['interval_number'], inplace=True)

                    df.columns = ['icp_identifier',
                                'meter_serial_number',
                                'logical_channel',
                                'channel_number',
                                'rcc_period',
                                'from_datetime',
                                'interval_number',
                                'consumption_value',
                                ]
                    
                    df['from_datetime'] =  pd.to_datetime(df['from_datetime'], format='%Y%m%d')
                    df['to_datetime'] = df.apply(lambda x: pd.Timestamp(x['from_datetime'], tz='Pacific/Auckland') + pd.to_timedelta(x.interval_number * 30 * 60 - 1, unit='S'), axis=1)
                    df = df[(df['from_datetime']==df['to_datetime'].dt.date) & (df['consumption_value'].notna())]
                    df['from_datetime'] = df.apply(lambda x: pd.Timestamp(x['from_datetime'], tz='Pacific/Auckland') + pd.to_timedelta((x.interval_number - 1) * 30 * 60, unit='S'), axis=1)
                    
                    df['energy_flow_direction'] = df['rcc_period'].apply(lambda x: 'I' if x=='EG24' else 'X')
                    df['uom'] = df.apply(lambda x: None if pd.isnull(x['consumption_value']) else 'KWH', axis=1)
                    df['reading_type'] = df.apply(lambda x: 'M' if pd.isnull(x['consumption_value']) else 'A', axis=1)
                    df['hhr_flag'] = 'Y'

                    df = df[df['consumption_value'].notna()]    # drop all missing rows
                    df = df.round({'consumption_value': 4})

                    df = df[[f.name for f in HalfHourReads._meta.get_fields() if f.name not in ['id','filepath', 'filename']]]

                    task_result_1 = hhrreads(data_input=df, filepath=to_key, filename=f, raise_errors=True)

                    # Midnight reads
                    df = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, engine='python')
                    d_cols= [1] + [i for i in range(9,59)]
                    df.drop(labels=d_cols, axis=1, inplace=True)
                    df.columns = ['icp_identifier',
                                'meter_serial_number',
                                'logical_channel',
                                'channel_number',
                                'rcc_period',
                                'channel_total_at_datetime',    # reading date
                                'checksum',     # validation flag
                                'channel_total_read',   # midnight reading value
                                ]
                    df['channel_total_at_datetime'] = pd.to_datetime(df['channel_total_at_datetime'], format='%Y%m%d')
                    df['channel_total_at_datetime'] = df.apply(lambda x: x['channel_total_at_datetime'].replace(hour=23, minute=59, second=59), axis=1)
                    df['channel_total_at_datetime'] = df['channel_total_at_datetime'].dt.tz_localize('Pacific/Auckland')
                    
                    df['from_datetime'] = None
                    df['interval_number'] = 'ED'
                    df['energy_flow_direction'] = df['rcc_period'].apply(lambda x: 'I' if x=='EG24' else 'X')
                    df['checksum'] = df.apply(lambda x: 'Y' if x['checksum']=='P' else 'N', axis=1)
                    df['hhr_flag'] = 'Y'

                    df['uom'] = df.apply(lambda x: None if pd.isnull(x['channel_total_read']) else 'KWH', axis=1)
                    df['channel_total_reading_type'] = df.apply(lambda x: 'M' if pd.isnull(x['channel_total_read']) else 'A', axis=1)

                    df = df[df['channel_total_read'].notna()]    # drop all missing rows
                    df = df.round({'channel_total_read': 4})

                    df = df[[f.name for f in MidnightReads._meta.get_fields() if f.name not in ['id','filepath', 'filename']]]

                    task_result_2 = midnightreads(data_input=df, filepath=to_key, filename=f, raise_errors=True)

                    task_result[f].append([{'HalfHourReads' : task_result_1}, {'MidnightReads' : task_result_2}])

                    move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)

                # SMCO Standard HERM V2
                if dataSource=='SMC':
                    # Half hour reads
                    df = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, engine='python')
                    d_cols=[1,7,8,9]
                    df.drop(labels=d_cols, axis=1, inplace=True)  # split off midnight reads / # drop MEP meter asset number
                    df = df.melt(id_vars=[x for x in range(0,10) if x not in d_cols], var_name='interval_number', value_name='consumption_value')
                    z = dict(zip(range(10,60), range(1,51)))
                    df['interval_number'] = df['interval_number'].map(z)
                    df.sort_values(by=[x for x in range(0,10) if x not in d_cols] + ['interval_number'], inplace=True)

                    df.columns = ['icp_identifier',
                                'meter_serial_number',
                                'logical_channel',
                                'channel_number',
                                'rcc_period',
                                'from_datetime',
                                'interval_number',
                                'consumption_value',
                                ]
                    
                    df['from_datetime'] =  pd.to_datetime(df['from_datetime'], format='%Y%m%d')
                    df['to_datetime'] = df.apply(lambda x: pd.Timestamp(x['from_datetime'], tz='Pacific/Auckland') + pd.to_timedelta(x.interval_number * 30 * 60 - 1, unit='S'), axis=1)
                    df = df[(df['from_datetime']==df['to_datetime'].dt.date) & (df['consumption_value'].notna())]
                    df['from_datetime'] = df.apply(lambda x: pd.Timestamp(x['from_datetime'], tz='Pacific/Auckland') + pd.to_timedelta((x.interval_number - 1) * 30 * 60, unit='S'), axis=1)
                    
                    df['energy_flow_direction'] = df['rcc_period'].apply(lambda x: 'I' if x=='EG24' else 'X')
                    df['uom'] = df.apply(lambda x: None if pd.isnull(x['consumption_value']) else 'KWH', axis=1)
                    df['reading_type'] = df.apply(lambda x: 'M' if pd.isnull(x['consumption_value']) else 'A', axis=1)
                    df['channel_number'] = df['channel_number'].apply(lambda x: int(x[:3]) if '|' in x else int(x))     # take first register number
                    df['hhr_flag'] = 'Y'

                    df = df[df['consumption_value'].notna()]    # drop all missing rows
                    df = df.round({'consumption_value': 4})

                    df = df[[f.name for f in HalfHourReads._meta.get_fields() if f.name not in ['id','filepath', 'filename']]]
                    
                    task_result_1 = hhrreads(data_input=df, filepath=to_key, filename=f, raise_errors=True)

                    # Midnight reads
                    df = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, engine='python')
                    d_cols= [1,8] + [i for i in range(10,60)]
                    df.drop(labels=d_cols, axis=1, inplace=True)
                    df.columns = ['icp_identifier',
                                'meter_serial_number',
                                'logical_channel',
                                'channel_number',
                                'rcc_period',
                                'channel_total_at_datetime',    # reading date
                                'checksum',     # validation flag
                                'channel_total_read',   # midnight reading value
                                ]
                    df['channel_total_at_datetime'] = pd.to_datetime(df['channel_total_at_datetime'], format='%Y%m%d')
                    df['channel_total_at_datetime'] = df.apply(lambda x: x['channel_total_at_datetime'].replace(hour=23, minute=59, second=59), axis=1)
                    df['channel_total_at_datetime'] = df['channel_total_at_datetime'].dt.tz_localize('Pacific/Auckland')
                    
                    df['from_datetime'] = None
                    df['interval_number'] = 'ED'
                    df['energy_flow_direction'] = df['rcc_period'].apply(lambda x: 'I' if x=='EG24' else 'X')
                    df['checksum'] = df.apply(lambda x: 'Y' if x['checksum']=='P' else 'N', axis=1)
                    df['channel_number'] = df['channel_number'].apply(lambda x: int(x[:3]) if '|' in x else int(x))     # take first register number
                    df['hhr_flag'] = 'Y'

                    df['uom'] = df.apply(lambda x: None if pd.isnull(x['channel_total_read']) else 'KWH', axis=1)
                    df['channel_total_reading_type'] = df.apply(lambda x: 'M' if pd.isnull(x['channel_total_read']) else 'A', axis=1)

                    df = df[df['channel_total_read'].notna()]    # drop all missing rows
                    df = df.round({'channel_total_read': 4})

                    df = df[[f.name for f in MidnightReads._meta.get_fields() if f.name not in ['id','filepath','filename']]]

                    task_result_2 = midnightreads(data_input=df, filepath=to_key, filename=f, raise_errors=True)
                    
                    task_result[f].append([{'HalfHourReads' : task_result_1}, {'MidnightReads' : task_result_2}])
                    
                    move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)

    return task_result

@app.task
def vect_rr(from_key='validate/rr/vect', to_key='archive/rr/vect'):
    
    task_result = {}
    s3 = boto3.client('s3')
    paginator = s3.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=bucket, Prefix=from_key)

    filenames = []
    for result in pages:
        if 'Contents' in result:
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]	# uses '/' as separator for items in list
                if files!='': filenames.append(files)
        else:
            task_result['Result'] = ['No files found']
    
    if filenames!=[]:
        for f in filenames:
            # Get content
            csv_obj = s3.get_object(Bucket=bucket, Key=from_key + '/' + f)
            body = csv_obj['Body']
            csv_string = body.read().decode('utf-8')
            # Standard DRR Specification
            if not csv_string:
                s3_deletefile(f=f, from_bucket=bucket, from_key=from_key)
                task_result[f] = {'RegisterReads' : 'No data to parse from file'}

            else:

                try:
                    df = pd.read_csv(StringIO(csv_string), header=None, engine='python')

                    d_cols= [2,6,8,9]
                    df.drop(labels=d_cols, axis=1, inplace=True)
                    df.columns = ['icp_identifier',
                                    'reading_date',    # reading date CCYYMMDD
                                    'register_number',
                                    'value',        # round to 4 decimals
                                    'reading_type', # convert R/E to A/E/M
                                    'reading_time',     # reading time HH24MMSS
                                    'meter_serial_number',
                                    ]

                    df['reading_date'] = pd.to_datetime(df['reading_date'], format='%Y%m%d')
                    df['reading_time'] = pd.to_datetime(df['reading_time'], format='%H%M%S')
                    df['reading_time'] = df.apply(lambda x: x['reading_date'].replace(hour=23, minute=59, second=59) if pd.isnull(x['reading_time']) else x['reading_time'], axis=1)
                    df['timestamp'] = df.apply(lambda x: x['reading_date'].replace(hour=x['reading_time'].hour, minute=x['reading_time'].minute, second=x['reading_time'].second), axis=1)
                    df['timestamp'] = df['timestamp'].dt.tz_localize('Pacific/Auckland')
                    df['stoptime'] = df['timestamp']
                    
                    df['reading_type'] = df.apply(lambda x: 'A' if x['reading_type']=='R' else 'M', axis=1)
                    df['uom'] = df.apply(lambda x: None if pd.isnull(x['value']) else 'KWH', axis=1)
                    df['energy_flow_direction'] = 'X'      # Note VECT data does not explicitly provide this
                    df['logical_channel'] = None           # Note VECT data does not explicitly provide this
                    df['rcc_period'] = None                # Note VECT data does not explicitly provide this

                    df = df[df['value'].notna()]    # drop all missing rows
                    df = df.round({'value': 4})

                    df = df[[f.name for f in RegisterReads._meta.get_fields() if f.name not in ['id','filepath','filename']]]
                    # Upload to database
                    output = registerreads(data_input=df, filepath=to_key, filename=f, raise_errors=True)

                    task_result[f] = {'RegisterReads' : output}

                    move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)

                except Exception as e:
                    task_result[f] = {'RegisterReads': str(e)}
                    raise
                
                
    return task_result


# RECORD ALL MISSING DATA IN OBJECT 'customers.models.MissingHalfHourReads'
def custom_sql(query_statement):
    cursor = connection.cursor()
    cursor.execute(query_statement)

    col_names = []
    for elt in cursor.description:
        col_names.append(elt[0])

    # Construct the database in a dataframe with column headers
    df = pd.DataFrame(cursor.fetchall(), columns=col_names)

    return df

@app.task
def raise_missing():

    taskresult = {}
    MissingHalfHourReads.objects.all().delete()

    df = custom_sql("   \
        WITH md AS (SELECT LEAST(MAX(u.start_date)) start_date, GREATEST(MAX(o.from_datetime), CASE WHEN MAX(u.finalled_date) IS NULL AND MAX(o.from_datetime) IS NULL THEN NOW() - INTERVAL '2 DAYS' ELSE MAX(u.finalled_date) END) end_date FROM customers_halfhourreads o LEFT OUTER JOIN customers_customers u ON (o.icp_identifier_id=u.id))  \
		SELECT      \
			t1.id icp_identifier_id,  \
	        t1.meter_serial_number,     \
			t1.logical_channel,     \
	        t1.channel_number,      \
			t1.rcc_period,      \
	        t1.energy_flow_direction,       \
	        t2.interval_number,     \
	        cal.timestamptz from_datetime,      \
	        t2.to_datetime,     \
	        t2.consumption_value,       \
	        t2.reading_type,        \
	        t2.uom,     \
	        t2.hhr_flag     \
		FROM generate_series( (SELECT start_date from md)::timestamptz,     \
					        (SELECT end_date from md)::timestamptz,     \
					            '30 minutes'::interval) cal     \
        CROSS JOIN (SELECT u.id, u.icp_identifier, o.meter_serial_number, o.logical_channel, o.channel_number, o.rcc_period, o.energy_flow_direction, LEAST(MIN(o.from_datetime)) start_date, GREATEST(MAX(o.from_datetime), CASE WHEN MAX(u.finalled_date) IS NULL AND MAX(o.from_datetime) IS NULL THEN NOW() - INTERVAL '2 DAYS' ELSE MAX(u.finalled_date) END)::date end_date      \
			        FROM customers_halfhourreads o      \
                    RIGHT OUTER JOIN customers_customers u ON (o.icp_identifier_id=u.id)        \
		   	        GROUP BY u.id, u.icp_identifier, o.meter_serial_number, o.logical_channel, o.channel_number, o.rcc_period, o.energy_flow_direction) t1       \
		LEFT JOIN customers_halfhourreads t2        \
	        ON (t1.meter_serial_number=t2.meter_serial_number)      \
		        AND (t1.id=t2.icp_identifier_id)        \
		        AND (cal.timestamptz=t2.from_datetime)      \
		        AND (t1.channel_number=t2.channel_number)       \
		        AND (t1.energy_flow_direction=t2.energy_flow_direction)     \
		WHERE t2.consumption_value IS NULL      \
	            AND t1.start_date <= cal.timestamptz        \
	            AND t1.end_date >= cal.timestamptz      \
        ORDER BY t1.id, t2.meter_serial_number, t2.channel_number, t2.energy_flow_direction, cal.date;"   
        )

    if len(df)!=0:
        df.insert(0, 'id', value='')
        df['from_datetime'] = df['from_datetime'].dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        cols = [f.name for f in MissingHalfHourReads._meta.get_fields()][1:]
        cols.insert(0,'id')

        data = Dataset(headers=cols)
        data.extend(df.to_records(index=False))

        obj = MissingHalfHourReadsResource()
        result = obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        results = [result.has_validation_errors(), result.has_errors()]
        if any(results):
            taskresult['Result'] = [{'Errors': result.invalid_rows}]

        else:
            result = obj.import_data(data, dry_run=False, use_transactions=True)
            taskresult['Result'] = [{'Imported rows': result.totals}]
    else:
        taskresult['Result'] = 'No missing data rows'

    return taskresult


@app.task
def update_billing_customers():

    json_response = XeroRequestsCustomers()
    print(json_response)

    return json_response