from django.shortcuts import render, redirect
import customers.models
import utils.data
from sqlalchemy import create_engine
from django.conf import settings

import customers.resource
from tablib import Dataset

from django.contrib import messages

from django.contrib.auth.decorators import login_required

# Create your views here.
@login_required
def metdata(request):

    if request.method =='POST':

        if 'hhr_import' in request.POST:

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

                if filenames_from==[] : messages.warning(request, 'No files to import, ' + 'Not found')

            except KeyError as e:
                messages.warning(request, 'No files to import, ' + str(e) + ', not found')

            # Import data to tables [do not replace archived data]
            archive_list = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=to_key)
            for item in archive_list['Contents']:
                files = item['Key'].split(to_key + "/")[1]     # only works if files are in root directory of key
                if files!='' : filenames_to.append(files)

            filenames = [x for x in filenames_from if not x in filenames_to]
            print(filenames)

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
                    messages.error(request, "Errors: " + str(result_hhr.invalid_rows) + ',' + str(result_hhr_f.invalid_rows))

                else:
                    result = resource_hhr.import_data(data, dry_run=False, use_transactions=True)
                    result_f = resource_hhr_f.import_data(data_f, dry_run=False, use_transactions=True)
                    messages.success(request, "Import successful: " + str(result) + " , " + str(result_f))

                    for row in result:
                        print('Updated row ', row.object_id, row.import_type)

                    utils.data.move_file(f, from_bucket=utils.credentials.bucket, from_key=from_key, to_bucket=utils.credentials.bucket, to_key=to_key)

        if 'rr_import' in request.POST:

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
            
                if filenames_from==[] : messages.warning(request, 'No files to import, Not found')

            except KeyError as e:
                messages.warning(request, 'No files to import, ' + str(e) + ', Not found')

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
                    messages.success("Import successful" + str(result))

                    for row in result:
                        print('Updated row ', row.object_id, row.import_type)

                    utils.data.move_file(f, from_bucket=utils.credentials.bucket, from_key=from_key, to_bucket=utils.credentials.bucket, to_key=to_key)

    return render(request, 'customers/home.html')
