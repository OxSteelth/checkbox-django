from django.shortcuts import render, redirect
import customers.models
import utils.data
from sqlalchemy import create_engine
from django.conf import settings

import customers.resource
from tablib import Dataset

from django.contrib.auth.decorators import login_required

# Schedule 15.1 and 15.2, 15.3, clause 11
# Validation on data when recieving could include:
    # estimated vs actuals, IHUB estimates missing values, VECT doesn't
    # missing data
    # invalid dates and times
    # unexpected zeros
    # negative values
    # comparison with expected or previous flow patterns
    # midnight reads that are not monotonic increasing
    # and inconsistency between the difference between midnight reads and the sum of the day's trading periods

# Create your views here.
@login_required
def metdata(request):

    if request.method =='POST':
        
        if 'reports' in request.POST:
            ls_assets, ls_deployment, ls_events, ls_eventservices, ls_loadprofile, ls_reads = \
                [], [], [], [], [], []

            key = 'reports'

            try:
                ls_assets = utils.data.get_data(ls_assets, remotepath='/OUT/Assets', key=key)
                ls_deployment = utils.data.get_data(ls_deployment, remotepath='/OUT/Deployment', key=key)
                ls_events = utils.data.get_data(ls_events, remotepath='/OUT/Events', key=key)
                ls_eventservices = utils.data.get_data(ls_eventservices, remotepath='/OUT/EventServices', key=key)
                ls_loadprofile = utils.data.get_data(ls_loadprofile, remotepath='/OUT/LoadProfile', key=key)
                ls_reads = utils.data.get_data(ls_reads, remotepath='/OUT/Reads', key=key)

                files = len(ls_assets) + len(ls_deployment) + len(ls_events) + len(ls_eventservices) + len(ls_loadprofile) + len(ls_reads)
                print(str(files) + ' files have been added')
                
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
                            utils.data.delete_file(remotepath)

            except Exception as e:
                print('Failed to process', e)

        if 'hhr_getdata' in request.POST:

            # Get raw data files and save to s3 bucket
            ls = []
            
            ls = utils.data.get_data(ls, remotepath='/OUT/HHR', key='validate/hhr')
            
            files = len(ls)
            print(str(files) + ' files have been added')

            for ts, file, remotepath in ls:
                utils.data.delete_file(remotepath)

        if 'hhr_validate' in request.POST:

            # Retrieve list of files
            from_key = 'validate/hhr'
            to_key = 'upload/hhr'
            result = utils.data.s3.list_objects_v2(Bucket='3tcompany', Prefix=from_key)

            filenames = []
            
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]     # only works if files are in root directory of key
                filenames.append(files)

            if len(filenames)!=0:

                for f in filenames:

                    # Process hhr data
                    df, df_f, file_type = utils.data.file_hhr(f, bucket='3tcompany', key=from_key)

                    # validation steps here
                    print('File type:', file_type, ';', 'filename:', f)

                    # then move file from 'validate' to 'upload'
                    utils.data.move_file(f, from_bucket='3tcompany', from_key=from_key, to_bucket='3tcompany', to_key=to_key)

            elif len(filenames)==0:
                print('No files to validate')

        if 'hhr_import' in request.POST:

            # Retrieve list of files
            from_key = 'upload/hhr'
            to_key = 'archive/hhr'
            result = utils.data.s3.list_objects_v2(Bucket='3tcompany', Prefix=from_key)

            filenames = []
            
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]     # only works if files are in root directory of key
                filenames.append(files)

            # Import data to tables

            for f in filenames:

                # Set headers
                cols = [f.name for f in customers.models.HHR._meta.get_fields()][1:]
                cols.insert(0,'id')
                cols_f = [f.name for f in customers.models.HHREODL._meta.get_fields()][1:]
                cols_f.insert(0,'id')

                data, data_f = Dataset(headers=cols), Dataset(headers=cols_f)

                # Prepare datasets
                df, df_f, file_type = utils.data.file_hhr(f, bucket='3tcompany', key=from_key)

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
                    print("Error", result_hhr.invalid_rows, result_hhr_f.invalid_rows)

                else:
                    result = resource_hhr.import_data(data, dry_run=False, use_transactions=True)
                    result_f = resource_hhr_f.import_data(data_f, dry_run=False, use_transactions=True)
                    print("Import successful", result, result_f)

                    for row in result:
                        print('Updated row ', row.object_id, row.import_type)

                    utils.data.move_file(f, from_bucket='3tcompany', from_key=from_key, to_bucket='3tcompany', to_key=to_key)

        if 'rr_getdata' in request.POST:

            # Get raw data files and save to s3 bucket
            ls = []
            
            ls = utils.data.get_data(ls, remotepath='/OUT/RR', key='validate/rr')
            
            files = len(ls)
            print(str(files) + ' files have been added')

            for ts, file, remotepath in ls:
                utils.data.delete_file(remotepath)

        if 'rr_validate' in request.POST:
            # Retrieve list of files
            from_key = 'validate/rr'
            to_key = 'upload/rr'
            result = utils.data.s3.list_objects_v2(Bucket='3tcompany', Prefix=from_key)

            filenames = []
            
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]     # only works if files are in root directory of key
                filenames.append(files)

            if len(filenames)!=0:

                for f in filenames:

                    # Process RR data
                    df = utils.data.file_rr(f, bucket='3tcompany', key=from_key)

                    # validation steps here
                    print('Filename:', f)

                    # then move file from 'validate' to 'upload'
                    utils.data.move_file(f, from_bucket='3tcompany', from_key=from_key, to_bucket='3tcompany', to_key=to_key)

            elif len(filenames)==0:
                print('No files to validate')

        if 'rr_import' in request.POST:

            # Retrieve list of files
            from_key = 'upload/rr'
            to_key = 'archive/rr'
            result = utils.data.s3.list_objects_v2(Bucket='3tcompany', Prefix=from_key)

            filenames = []
            
            for item in result['Contents']:
                files = item['Key'].split(from_key + "/")[1]     # only works if files are in root directory of key
                filenames.append(files)

            # Import data to tables

            for f in filenames:

                # Set headers
                cols = [f.name for f in customers.models.RR._meta.get_fields()][1:]
                cols.insert(0,'id')

                data = Dataset(headers=cols)

                # Prepare datasets
                df = utils.data.file_rr(f, bucket='3tcompany', key=from_key)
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
                    print("Import successful", result)

                    for row in result:
                        print('Updated row ', row.object_id, row.import_type)

                    utils.data.move_file(f, from_bucket='3tcompany', from_key=from_key, to_bucket='3tcompany', to_key=to_key)

    return render(request, 'customers/home.html')


