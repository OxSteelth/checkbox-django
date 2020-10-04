from mysite.celery import app
from django.db.models import Avg, Max, Min, Sum
from dateutil.relativedelta import relativedelta

from reconciliation.models import *
from customers.models import *
import reconciliation.resource

from tablib import Dataset
import utils

from datetime import date, timedelta
import pandas as pd


# ON 1ST OF EACH MONTH
# ESTIMATE MISSING DATA
# VALIDATE DATA IS MONOTONIC INCREASING
# VALIDATE HHR INTERVALS EQUAL TO DAY SUM


# PERIODIC TASKS FOR RECONCILIATION [CALCULATE AND POPULATE DATABASE]

@app.task
def hhrvols():
    task_result = {}

    # Check there are no files for validation in the bucket
    
    key = 'validate' + '/' + 'hhr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=key)

    filenames = []

    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)

        task_result['VALIDATE_FILES'] = ['Validate files' + str(filenames)]

    elif filenames==[]:

        try:
            current_date = date.today() - relativedelta(months=1)
            billing_month = current_date.month
            billing_year = current_date.year

            df = utils.reconciliation.s_hhrvols(billing_month=billing_month, billing_year=billing_year)
            tp = len(df.columns) + len(df.index.levels)
            cols = [f.name for f in reconciliation.models.HHRVols._meta.get_fields()][1:tp]
            cols.append(reconciliation.models.HHRVols._meta.get_fields()[-1].name)

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhrvols = reconciliation.resource.HHRVolsResource()
            result = resource_hhrvols.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            
            if any(errors):
                task_result['RESULT_ERROR'] = [str(errors.invalid_rows)]

            else:
                task_result['RESULT'] = [str(resource_hhrvols.import_data(data, dry_run=False, use_transactions=True))]

        except KeyError as e:
            task_result['RESULT_ERROR'] = [str(e)]

        except IndexError as e:
            task_result['RESULT_ERROR'] = [str(e)]


    return task_result

@app.task
def icpdays():
    task_result = {}

    # Check there are no files for validation in the bucket
    
    key = 'validate' + '/' + 'hhr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=key)

    filenames = []

    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)

        task_result['VALIDATE_FILES'] = ['Validate files' + str(filenames)]

    elif filenames==[]:

        try:
            current_date = date.today() - relativedelta(months=1)
            billing_month = current_date.month
            billing_year = current_date.year

            df = utils.reconciliation.s_icpdays(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in reconciliation.models.ICPDays._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_icpdays = reconciliation.resource.ICPDaysResource()
            result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]

            if any(errors):
                task_result['RESULT_ERROR'] = [str(errors.invalid_rows)]

            else:
                task_result['RESULT'] = [str(resource_icpdays.import_data(data, dry_run=False, use_transactions=True))]

        except KeyError as e:
            task_result['RESULT_ERROR'] = [str(e)]
    
        except IndexError as e:
            task_result['RESULT_ERROR'] = [str(e)]

    return task_result

@app.task
def billed():
    task_result = {}

    # Check there are no files for validation in the bucket
    
    key = 'validate' + '/' + 'hhr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=key)

    filenames = []

    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)

        task_result['VALIDATE_FILES'] = ['Validate files' + str(filenames)]

    elif filenames==[]:

        try:
            current_date = date.today() - relativedelta(months=1)
            billing_month = current_date.month
            billing_year = current_date.year

            df = utils.reconciliation.s_billed(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in reconciliation.models.Billed._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_billed = reconciliation.resource.BilledResource()
            result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]

            if any(errors):
                task_result['RESULT_ERROR'] = [str(errors.invalid_rows)]

            else:
                task_result['RESULT'] = [str(resource_billed.import_data(data, dry_run=False, use_transactions=True))]

        except KeyError as e:
            task_result['RESULT_ERROR'] = [str(e)]

        except IndexError as e:
            task_result['RESULT_ERROR'] = [str(e)]

            
    return task_result

@app.task
def hhraggr():
    task_result = {}

    # Check there are no files for validation in the bucket
    
    key = 'validate' + '/' + 'hhr'
    result = utils.data.s3.list_objects_v2(Bucket=utils.credentials.bucket, Prefix=key)

    filenames = []

    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)

        task_result['VALIDATE_FILES'] = ['Validate files' + str(filenames)]

    elif filenames==[]:

        try:
            current_date = date.today() - relativedelta(months=1)
            billing_month = current_date.month
            billing_year = current_date.year

            df = utils.reconciliation.s_hhraggr(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in reconciliation.models.HHRAggr._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhraggr = reconciliation.resource.HHRAggrResource()
            result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]

            if any(errors):
                task_result['RESULT_ERROR'] = [str(errors.invalid_rows)]

            else:
                task_result['RESULT'] = [str(resource_hhraggr.import_data(data, dry_run=False, use_transactions=True))]

        except KeyError as e:
            task_result['RESULT_ERROR'] = [str(e)]

        except IndexError as e:
            task_result['RESULT_ERROR'] = [str(e)]

    return task_result