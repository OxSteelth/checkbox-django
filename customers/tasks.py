from pysftp.helpers import known_hosts
from mysite.celery import app
from customers.models import *
from customers.resource import *
from dash.models import *

import pandas as pd
from tablib import Dataset

from django.db import connection
from utils.data import *
from utils.credentials import *

# GET MEP EVENT FILES
@app.task
def ihub_events():
    task_result = {}

    ls_assets, ls_deployment, ls_events, ls_eventservices, ls_loadprofile, ls_reads = \
    [], [], [], [], [], []

    key = 'mep_events/ihub'

    try:
        host=host_ihub
        user=user_ihub
        pw=pw_ihub
        port=port_ihub

        ls_assets = getfiles(
            ls=ls_assets,
            host=host,user=user,pw=pw,port=port,                    
            remotepath='/OUT/Assets', key=key,
            known_hosts=known_hosts_ihub
            )
        ls_deployment = getfiles(
            ls=ls_deployment,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Deployment', key=key,
            known_hosts=known_hosts_ihub
            )
        ls_events = getfiles(
            ls=ls_events,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Events', key=key,
            known_hosts=known_hosts_ihub
            )
        ls_eventservices = getfiles(
            ls=ls_eventservices,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/EventServices', key=key,
            known_hosts=known_hosts_ihub
            )
        ls_loadprofile = getfiles(
            ls=ls_loadprofile,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/LoadProfile', key=key,
            known_hosts=known_hosts_ihub
            )
        ls_reads = getfiles(
            ls=ls_reads,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Reads', key=key,
            known_hosts=known_hosts_ihub
            )

        files = len(ls_assets) + len(ls_deployment) + len(ls_events) + len(ls_eventservices) + len(ls_loadprofile) + len(ls_reads)
        task_result['Result'] = [str(files) + ' files have been added']
        
        ls = [ls_assets,ls_deployment,ls_events,ls_eventservices,ls_loadprofile,ls_reads]

        if ls:
            for i in ls:
                for ts, file, remotepath in i:
                    
                    # record in Notifications model
                    if not file.lower().endswith('.md5'):
                        nt = Notifications(category='EVENT',filename=file,date_added=ts,status='CHECK',)
                        nt.save()

                    deletefile(remotepath,host=host_ihub,user=user_ihub,pw=pw_ihub,port=port_ihub,known_hosts=known_hosts_ihub)

    except Exception as e:
        task_result['Result'] = ['Failed to process' + str(e)]

    return task_result

@app.task
def vect_events():
    task_result = {}
    ls_events = []
    key = 'mep_events/vect'

    try:
        host=host_vect
        user=user_vect
        pw=pw_vect
        port=port_vect

        ls_events = getfiles(
            ls=ls_events,
            host=host,user=user,pw=pw,port=port,                    
            remotepath='/SFTP/Events', key=key,
            known_hosts=known_hosts_vect
            )

        files = len(ls_events)
        task_result['Result'] = [str(files) + ' files have been added']
        
        ls = [ls_events]

        if ls:
            for i in ls:
                for ts, file, remotepath in i:
                    # record in Notifications model
                    if not file.lower().endswith('.md5'):
                        nt = Notifications(category='EVENT', filename=file, date_added=ts, status='CHECK',)
                        nt.save()

                    deletefile(remotepath,host=host_vect,user=user_vect,pw=pw_vect,port=port_vect,known_hosts=known_hosts_vect)

    except Exception as e:
        task_result['Result'] = ['Failed to process' + e]

    return task_result

# GET READS: HHR AND RR DATA FROM SFTP SERVER(S)
@app.task
def ihub_reads():
    task_result = {}
    ls_hourhourreads = []
    ls_registerreads = []
    host, user, pw, port = host_ihub, user_ihub, pw_ihub, port_ihub

    # Get raw HHR data files and save to s3 bucket
    ls_hourhourreads = getfiles(ls=ls_hourhourreads,host=host,user=user,pw=pw,port=port,
        remotepath='/OUT/HHR', key='validate/hhr',
        known_hosts=known_hosts_ihub)

    for ts, file, remotepath in ls_hourhourreads:
        if not file.lower().endswith('.md5'):
            nt = Notifications(category='READ',filename=file,date_added=ts,status='PROCESSING',)
            nt.save()
        deletefile(remotepath,host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_ihub)

    # Get raw RR data files and save to s3 bucket
    ls_registerreads = getfiles(ls=ls_registerreads,host=host,user=user,pw=pw,port=port,
        remotepath='/OUT/RR', key='validate/rr',
        known_hosts=known_hosts_ihub)
    
    for ts, file, remotepath in ls_registerreads:
        if not file.lower().endswith('.md5'):
            nt = Notifications(category='READ',filename=file,date_added=ts,status='PROCESSING',)
            nt.save()
        deletefile(remotepath,host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_ihub)

    # Summary of task
    files = len(ls_hourhourreads) + len(ls_registerreads)
    task_result['RESULT'] = [str(files) + ' file(s) added']

    return task_result


@app.task
def vect_reads():
    task_result = {}
    ls_hourhourreads = []
    ls_registerreads = []
    host, user, pw, port = host_vect, user_vect, pw_vect, port_vect

    # Get raw HHR data files and save to s3 bucket
    ls_hourhourreads = getfiles(ls=ls_hourhourreads,host=host,user=user,pw=pw,port=port,
        remotepath='/SFTP/HERM/Bulk', key='validate/hhr',
        known_hosts=known_hosts_vect)

    for ts, file, remotepath in ls_hourhourreads:
        if not file.lower().endswith('.md5'):
            nt = Notifications(category='READ',filename=file,date_added=ts,status='PROCESSING',)
            nt.save()
        deletefile(remotepath,host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_vect)

    # Get raw RR data files and save to s3 bucket
    ls_registerreads = getfiles(ls=ls_registerreads,host=host,user=user,pw=pw,port=port,
        remotepath='/SFTP/DailyRegisterRead', key='validate/rr',
        known_hosts=known_hosts_vect)
    
    for ts, file, remotepath in ls_registerreads:
        if not file.lower().endswith('.md5'):
            nt = Notifications(category='READ',filename=file,date_added=ts,status='PROCESSING',)
            nt.save()
        deletefile(remotepath,host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_vect)

    # Summary of task
    files = len(ls_hourhourreads) + len(ls_registerreads)
    task_result['RESULT'] = [str(files) + ' file(s) added']

    return task_result




# VALIDATE HHR/RR DATA AND UPLOAD TO DATABASE SERVER
@app.task
def hhr_data(from_key='validate', to_key='archive'):
    
    task_result = {}

    from_key, to_key = from_key + '/' + 'hhr', to_key + '/' + 'hhr'

    result = s3.list_objects_v2(Bucket=bucket, Prefix=from_key)

    filenames = []

    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)

    else:
        task_result['RESULT'] = ['NO FILES']

    if filenames!=[]:
            
        for f in filenames:

            # Process hhr data
            df, df_f, file_type = gethhr(f, bucket=bucket, key=from_key)
            df.columns = [f.name for f in HalfHourReads._meta.get_fields()][1:]
            df_f.columns = [f.name for f in MidnightReads._meta.get_fields()][1:]

            # validation steps here
            task_result[f] = [file_type]

            # Sort dataset df for validation
            df.sort_values(by=[
                'icp_identifier',
                'meter_serial_number',
                'channel_number',
                'energy_flow_direction',
                'from_datetime'
                ])

            check_intervals, check_missing, check_negatives = valid_hhr_values(df, df_f, file_type)
            valid_dates, valid_time = valid_hhr_dates(df, df_f, file_type)

            checks = {
                'interval_counts_ok':check_intervals,
                'no_missing_data':check_missing,
                'no_negative_values':check_negatives,
                'dates_valid':valid_dates,
                'times_valid':valid_time,
            }

            check_result = {}
            for key in checks:
                if checks[key] == False:
                    check_result[key] = checks[key]

            if len(check_result)>0:
                for i in check_result:
                    task_result[f].append(str(i) + "__" + str(check_result[i]))
                
                task_result[f].append('NOT VALID')

                # Record in Notifications model
                notification_object = Notifications.objects.get(filename=f)
                notification_object.status='CHECK'
                notification_object.message=task_result
                notification_object.save()

            elif len(check_result)==0:
                task_result[f].append('VALID')

                # Upload to database

                # Set headers
                cols = [f.name for f in HalfHourReads._meta.get_fields()][1:]
                cols.insert(0,'id')

                cols_f = [f.name for f in MidnightReads._meta.get_fields()][1:]
                cols_f.insert(0,'id')

                data, data_f = Dataset(headers=cols), Dataset(headers=cols_f)

                # Prepare datasets
                df, df_f, file_type = gethhr(f, bucket=bucket, key=from_key)

                df.insert(0, 'id', value='')
                df_f.insert(0, 'id', value='')

                data.extend(df.to_records(index=False))
                data_f.extend(df_f.to_records(index=False))

                resource_hhr, resource_hhr_f = HalfHourReadsResource(), MidnightReadsResource()

                # Dry run of import
                result_hhr = resource_hhr.import_data(data, dry_run=True, use_transactions=True, collect_failed_rows=True)
                result_hhr_f = resource_hhr_f.import_data(data_f, dry_run=True, use_transactions=True, collect_failed_rows=True)
                
                # Output result from dry run
                result = [
                    result_hhr.has_validation_errors(),
                    result_hhr.has_errors(),
                    result_hhr_f.has_validation_errors(),
                    result_hhr_f.has_errors()
                    ]

                # Actual data import
                if any(result):
                    task_result[f].append('Import_errors__' + str(result_hhr.invalid_rows) + '_' + str(result_hhr_f.invalid_rows))
                 
                    notification_object = Notifications.objects.get(filename=f)
                    notification_object.status='CHECK'
                    notification_object.message=task_result
                    notification_object.save()

                else:
                    result = resource_hhr.import_data(data, dry_run=False, use_transactions=True)
                    result_f = resource_hhr_f.import_data(data_f, dry_run=False, use_transactions=True)
                    task_result[f].append('Import successful__' + str(result) + "_" + str(result_f))
                    
                    notification_object = Notifications.objects.get(filename=f)
                    notification_object.delete()

                    move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)                

    return task_result

@app.task
def rr_data(from_key='validate', to_key='archive'):
    
    task_result = {}

    from_key, to_key = from_key + '/' + 'rr', to_key + '/' + 'rr'

    result = s3.list_objects_v2(Bucket=bucket, Prefix=from_key)

    filenames = []
    
    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]
            if files!='' : filenames.append(files)
    
    else:
        task_result['Result'] = ['NO FILES']
    
    if filenames!=[]:
        for f in filenames:
            
            # Process RR data
            df = getrr(f, bucket=bucket, key=from_key)

            # validation steps here
            task_result[f] = [f]

            # Sort dataset df for validation
            df.sort_values(by=[
                'RUNDATE',
                'ID',
                'SERIAL',
                'REGISTERNUMBER',
                'ENERGYFLOW',
                'TIMESTAMP',
                'STOPTIME',
                ])
            
            check_no_reads, check_missing, check_negatives, valid_dates = valid_rr_values(df)

            checks = {
                'contains_all_reads':check_no_reads,
                'no_missing_data':check_missing,
                'no_negative_values':check_negatives,
                'dates_valid':valid_dates,
                }

            check_result = {}
            for key in checks:
                if checks[key] == False:
                    check_result[key] = checks[key]

            if len(check_result)>0:
                for i in check_result:
                    task_result[f].append(str(i) + "__" + str(check_result[i]))
                
                task_result[f].append('NOT VALID')
                
                # Record in Notifications model
                notification_object = Notifications.objects.get(filename=f)
                notification_object.status='CHECK'
                notification_object.message=task_result
                notification_object.save()

            elif len(check_result)==0:
                task_result[f].append('VALID')
                
                # Upload to database

                # Set headers
                cols = [f.name for f in RegisterReads._meta.get_fields()][1:]
                cols.insert(0,'id')

                data = Dataset(headers=cols)

                # Prepare datasets
                df = getrr(f, bucket=bucket, key=from_key)
                df = df.iloc[:,12:]
                df.insert(0, 'id', value='')
                
                data.extend(df.to_records(index=False))
                
                resource = RegisterReadsResource()

                # Dry run of import
                result = resource.import_data(data, dry_run=True, use_transactions=True, collect_failed_rows=True)

                # Actual data import
                import_valid = [result.has_validation_errors(), result.has_errors()]
                if any(import_valid):
                    task_result[f].append('Import_errors__' + str(result.invalid_rows))
                    
                    # Record in Notifications model
                    notification_object = Notifications.objects.get(filename=f)
                    notification_object.status='CHECK'
                    notification_object.message=task_result
                    notification_object.save()

                else:
                    result = resource.import_data(data, dry_run=False, use_transactions=True)
                    task_result[f].append('Import successful__' + str(result))

                    notification_object = Notifications.objects.get(filename=f)
                    notification_object.delete()

                    move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)            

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
def missing_data():

    df = custom_sql("   \
        WITH md AS ( \
            SELECT MAX(from_datetime) end_date, \
            (MAX(from_datetime) - INTERVAL '1 DAYS') start_date \
            FROM customers_halfhourreads) \
        SELECT  \
            t1.icp_identifier_id,        \
            t1.meter_serial_number, \
            t2.logical_channel, \
            t1.channel_number,  \
            t2.rcc_period,  \
            t1.energy_flow_direction,   \
            t2.interval_number, \
            cal.timestamptz from_datetime,  \
            t2.to_datetime,     \
            t2.consumption_value,       \
            t2.reading_type,        \
            t2.uom,     \
            t2.hhr_flag        \
        FROM generate_series    \
            ( (SELECT start_date from md)::timestamptz  \
            , (SELECT end_date from md)::timestamptz    \
            , '30 minutes'::interval) cal   \
        CROSS JOIN (SELECT DISTINCT \
                    icp_identifier_id,  \
                    meter_serial_number,    \
                    channel_number, \
                    energy_flow_direction   \
                    FROM customers_halfhourreads) t1  \
        LEFT JOIN customers_halfhourreads t2  \
            ON (t2.meter_serial_number=t1.meter_serial_number)  \
            AND (t2.icp_identifier_id=t1.icp_identifier_id) \
            AND (t2.from_datetime=cal.timestamptz)  \
            AND (t2.channel_number=t1.channel_number)   \
            AND (t2.energy_flow_direction=t1.energy_flow_direction) \
        WHERE t2.consumption_value IS NULL  \
        ORDER BY    \
            t1.icp_identifier_id,   \
            t1.meter_serial_number, \
            t1.channel_number,  \
            t1.energy_flow_direction,   \
            cal.date;"
    )

    if len(df)!=0:
        df.insert(0, 'id', value='')
        df['from_datetime'] = df['from_datetime'].dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        cols = [f.name for f in MissingHalfHourReads._meta.get_fields()][1:]
        cols.insert(0,'id')

        data = Dataset(headers=cols)
        data.extend(df.to_records(index=False))

        resource_missinghhr = MissingHalfHourReadsResource()
        result = resource_missinghhr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        results = [result.has_validation_errors(), result.has_errors()]
        if any(results):
            print('Errors', result.invalid_rows)

        else:
            result = resource_missinghhr.import_data(data, dry_run=False, use_transactions=True)
            print(result.totals)