from mysite.celery import app
import customers.models

from tablib import Dataset

import utils.data


# PERIODIC TASKS FOR MEP DATA FILES [GET VALIDATE UPLOAD]
@app.task
def meter_reports():
    task_result = {}

    ls_assets, ls_deployment, ls_events, ls_eventservices, ls_loadprofile, ls_reads = \
    [], [], [], [], [], []

    key = 'mep_reports'

    try:
        host=utils.credentials.host_mep_ihub
        user=utils.credentials.user_mep_ihub
        pw=utils.credentials.pw_mep_ihub
        port=utils.credentials.port_mep_ihub

        ls_assets = utils.data.get_data(
            ls=ls_assets,
            host=host,user=user,pw=pw,port=port,                    
            remotepath='/OUT/Assets', key=key
            )
        ls_deployment = utils.data.get_data(
            ls=ls_deployment,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Deployment', key=key
            )
        ls_events = utils.data.get_data(
            ls=ls_events,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Events', key=key
            )
        ls_eventservices = utils.data.get_data(
            ls=ls_eventservices,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/EventServices', key=key
            )
        ls_loadprofile = utils.data.get_data(
            ls=ls_loadprofile,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/LoadProfile', key=key
            )
        ls_reads = utils.data.get_data(
            ls=ls_reads,
            host=host,user=user,pw=pw,port=port,
            remotepath='/OUT/Reads', key=key
            )

        files = len(ls_assets) + len(ls_deployment) + len(ls_events) + len(ls_eventservices) + len(ls_loadprofile) + len(ls_reads)
        task_result['result'] = str(files) + ' files have been added'
        
        ls = [ls_assets,
            ls_deployment,
            ls_events,
            ls_eventservices,
            ls_loadprofile,
            ls_reads
            ]

        if ls:
            for i in ls:
                for ts, file, remotepath in i:
                    utils.data.delete_file(remotepath,
                        host=utils.credentials.host_mep_ihub,
                        user=utils.credentials.user_mep_ihub,
                        pw=utils.credentials.pw_mep_ihub,
                        port=utils.credentials.port_mep_ihub
                        )

    except Exception as e:
        task_result['result'] = 'Failed to process' + e

    return task_result

@app.task
def get_hhr_data():
    task_result = {}
    # Get raw data files and save to s3 bucket
    ls = []
    host=utils.credentials.host_mep_ihub
    user=utils.credentials.user_mep_ihub
    pw=utils.credentials.pw_mep_ihub
    port=utils.credentials.port_mep_ihub

    ls = utils.data.get_data(
        ls=ls,
        host=host,user=user,pw=pw,port=port,
        remotepath='/OUT/HHR', key='validate/hhr'
        )
    
    files = len(ls)
    task_result['result'] = str(files) + ' files have been added'

    for ts, file, remotepath in ls:
        utils.data.delete_file(remotepath,
            host=utils.credentials.host_mep_ihub,
            user=utils.credentials.user_mep_ihub,
            pw=utils.credentials.pw_mep_ihub,
            port=utils.credentials.port_mep_ihub
            )

    return task_result

@app.task
def get_rr_data():
    task_result = {}
    # Get raw data files and save to s3 bucket
    ls = []

    host=utils.credentials.host_mep_ihub
    user=utils.credentials.user_mep_ihub
    pw=utils.credentials.pw_mep_ihub
    port=utils.credentials.port_mep_ihub

    ls = utils.data.get_data(
        ls=ls,
        host=host,user=user,pw=pw,port=port,
        remotepath='/OUT/RR', key='validate/rr'
        )
    
    files = len(ls)
    task_result['result'] = str(files) + ' files have been added'

    for ts, file, remotepath in ls:
        utils.data.delete_file(remotepath,
            host=host,user=user,pw=pw,port=port
        )

    return task_result

@app.task
def validate_hhr_data():
    task_result = {}
    # Retrieve list of files
    from_key = 'validate/hhr'
    to_key = 'upload/hhr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=from_key)

    filenames = []

    try:
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)
        
        if filenames==[] : task_result['result'] = 'No files to validate, not found'

    except KeyError as e:
        task_result['result'] = 'No files to validate ' + str(e) + 'not found'

    for f in filenames:
        
        # Process hhr data
        df, df_f, file_type = utils.data.gethhr(f, bucket=utils.credentials.bucket, key=from_key)
        df.columns = [f.name for f in customers.models.HHR._meta.get_fields()][1:]
        df_f.columns = [f.name for f in customers.models.HHREODL._meta.get_fields()][1:]

        # validation steps here
        task_result['file'] = 'File type: ' + file_type + ' / ' + ' filename:' + f

        # Sort dataset df for validation
        df.sort_values(by=['icp_identifier',
            'meter_serial_number',
            'channel_number',
            'energy_flow_direction',
            'from_datetime'])

        check_intval, check_miss, check_negs = utils.data.valid_hhr_values(df, df_f, file_type)
        valid_dates, valid_time = utils.data.valid_hhr_dates(df, df_f, file_type)
        check_mi, check_daysum = utils.data.valid_hhr_monotonic(df, df_f, file_type, bypass=False, offset=-1)

        checks = {'interval_counts_ok':check_intval, 'no_missing_data':check_miss,'no_negative_values':check_negs,
            'dates_valid':valid_dates,'times_valid':valid_time,
            'mono_increasing':check_mi,
            'day_sum_is_consistent':check_daysum}

        result = {}
        for key in checks:
            if checks[key] == False:
                result[key] = checks[key]

        if len(result)==0:
            task_result['validation_status'] = 'Data is valid, ' + str(result)
            # then move file from 'validate' to 'upload' directory
            utils.data.move_file(f, from_bucket=utils.credentials.bucket, from_key=from_key, to_bucket=utils.credentials.bucket, to_key=to_key)   
        
        elif len(result)>0:
            for i in result:
                task_result[str(i)] = str(result[i])

    return task_result

@app.task
def validate_rr_data():
    task_result = {}
    # Retrieve list of files
    from_key = 'validate/rr'
    to_key = 'upload/rr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=from_key)

    filenames = []
    
    try:
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]
            if files!='' : filenames.append(files)
        
        if filenames==[] : task_result['result'] = 'No files to validate, Not found'

    except KeyError as e:
        task_result['result'] = 'No files to validate, ' + str(e) + ', Not found'

    for f in filenames:

        # Process RR data
        df = utils.data.getrr(f, bucket=utils.credentials.bucket, key=from_key)

        # validation steps here
        task_result['file'] = 'Filename: ' + str(f)

        # Sort dataset df for validation
        df.sort_values(by=['RUNDATE',
            'ID',
            'SERIAL',
            'REGISTERNUMBER',
            'ENERGYFLOW',
            'TIMESTAMP',
            'STOPTIME',
            ])
        
        check_noreads, check_miss, check_negs, valid_dates = utils.data.valid_rr_values(df)
        check_mi = utils.data.valid_rr_monotonic(df, bypass=False, offset=-1)

        checks = {'contains_all_reads':check_noreads, 'no_missing_data':check_miss,'no_negative_values':check_negs,
            'dates_valid':valid_dates,
            'mono_increasing':check_mi,
            }

        result = {}
        for key in checks:
            if checks[key] == False:
                result[key] = checks[key]

        if len(result)==0:
            task_result['validation_status'] = 'Data is valid, ' + str(result)
            # then move file from 'validate' to 'upload' directory
            utils.data.move_file(f, from_bucket=utils.credentials.bucket, from_key=from_key, to_bucket=utils.credentials.bucket, to_key=to_key)
        
        elif len(result)>0:
            for i in result:
                task_result[str(i)] = str(result[i])

    return task_result

@app.task
def upload_hhr_files():
    task_result = {}

    # Retrieve list of files
    from_key = 'upload/hhr'
    to_key = 'archive/hhr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=from_key)

    filenames_from = []
    filenames_to = []

    try:            
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]     # only works if files are in root directory of key
            if files!='' : filenames_from.append(files)

        if filenames_from==[] : task_result['result'] = 'No files to import, ' + 'Not found'

    except KeyError as e:
        task_result['result'] = 'No files to import, ' + str(e) + ', not found'


    # Import data to tables [do not replace archived data]
    archive_list = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=to_key)
    for item in archive_list['Contents']:
        files = item['Key'].split(to_key + "/")[1]     # only works if files are in root directory of key
        if files!='' : filenames_to.append(files)

    filenames = [x for x in filenames_from if not x in filenames_to]

    for f in filenames:

        # Set headers
        cols = [f.name for f in customers.models.HHR._meta.get_fields()][1:]
        cols.insert(0,'id')
        cols_f = [f.name for f in customers.models.HHREODL._meta.get_fields()][1:]
        cols_f.insert(0,'id')

        data, data_f = Dataset(headers=cols), Dataset(headers=cols_f)

        # Prepare datasets
        df, df_f, file_type = utils.data.gethhr(f, bucket=utils.credentials.bucket, key=from_key)

        df.insert(0, 'id', value='')
        df_f.insert(0, 'id', value='')

        data.extend(df.to_records(index=False))
        data_f.extend(df_f.to_records(index=False))

        resource_hhr, resource_hhr_f = customers.resource.HHRResource(), customers.resource.HHREODLResource()

        # Dry run of import
        result_hhr = resource_hhr.import_data(data, dry_run=True, use_transactions=True, collect_failed_rows=True)
        result_hhr_f = resource_hhr_f.import_data(data_f, dry_run=True, use_transactions=True, collect_failed_rows=True)
        
        # Output result from dry run
        result = [result_hhr.has_validation_errors(),
            result_hhr.has_errors(),
            result_hhr_f.has_validation_errors(),
            result_hhr_f.has_errors()
            ]

        # Actual data import
        if any(result):
            task_result['Errors'] = "Errors: " + str(result_hhr.invalid_rows) + ',' + str(result_hhr_f.invalid_rows)

        else:
            result = resource_hhr.import_data(data, dry_run=False, use_transactions=True)
            result_f = resource_hhr_f.import_data(data_f, dry_run=False, use_transactions=True)
            task_result['success'] = "Import successful: " + str(result) + " , " + str(result_f)
            
            for row in result:
                print('Updated row ', row.object_id, row.import_type)

            utils.data.move_file(f, from_bucket=utils.credentials.bucket, from_key=from_key, to_bucket=utils.credentials.bucket, to_key=to_key)

    return task_result

@app.task
def upload_rr_files():
    task_result = {}

    # Retrieve list of files
    from_key = 'upload/rr'
    to_key = 'archive/rr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=from_key)

    filenames_from = []
    filenames_to = []
    
    try:
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]     # only works if files are in root directory of key
            if files!='' : filenames_from.append(files)
    
        if filenames_from==[] : task_result['result'] = 'No files to import, Not found'

    except KeyError as e:
        task_result['result'] = 'No files to import, ' + str(e) + ', Not found'


    # Import data to tables [do not replace archived data]
    archive_list = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=to_key)

    for item in archive_list['Contents']:
        files = item['Key'].split(to_key + "/")[1]     # only works if files are in root directory of key
        if files!='' : filenames_to.append(files)

    filenames = [x for x in filenames_from if not x in filenames_to]

    for f in filenames:

        # Set headers
        cols = [f.name for f in customers.models.RR._meta.get_fields()][1:]
        cols.insert(0,'id')

        data = Dataset(headers=cols)

        # Prepare datasets
        df = utils.data.getrr(f, bucket=utils.credentials.bucket, key=from_key)
        df = df.iloc[:,12:]
        df.insert(0, 'id', value='')
        
        data.extend(df.to_records(index=False))
        
        resource = customers.resource.RRResource()

        # Dry run of import
        result = resource.import_data(data, dry_run=True, use_transactions=True, collect_failed_rows=True)

        # Actual data import
        if result.has_validation_errors() or result.has_errors():
            print("error", result.invalid_rows)
        
        else:
            result = resource.import_data(data, dry_run=False, use_transactions=True)
            task_result['success'] = "Import successful" + str(result)

            for row in result:
                print('Updated row ', row.object_id, row.import_type)

            utils.data.move_file(f, from_bucket=utils.credentials.bucket, from_key=from_key, to_bucket=utils.credentials.bucket, to_key=to_key)

    return task_result