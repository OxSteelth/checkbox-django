from mysite.celery import app

import reconciliation.models
import reconciliation.resource

from tablib import Dataset
import utils

from datetime import date
from dateutil.relativedelta import relativedelta

# SET UP BILLING MONTH FOR PERIODIC TASK
current_date = date.today() - relativedelta(months=1)
billing_month = current_date.month
billing_year = current_date.year

# PERIODIC TASKS FOR RECONCILIATION [CALCULATE AND POPULATE DATABASE]
@app.task
def hhrvols(billing_month=billing_month, billing_year=billing_year):
    task_result = {}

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
        task_result['result'] = "Error, " + errors.invalid_rows

    else:
        task_result['result'] = resource_hhrvols.import_data(data, dry_run=False, use_transactions=True)

    return task_result

@app.task
def icpdays(billing_month=billing_month, billing_year=billing_year):
    task_result = {}

    df = utils.reconciliation.s_icpdays(billing_month=billing_month, billing_year=billing_year)
    cols = [f.name for f in reconciliation.models.ICPDays._meta.get_fields()][1:]

    data = Dataset(headers=cols)
    data.extend(df.to_records(index=True))
    resource_icpdays = reconciliation.resource.ICPDaysResource()
    result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

    errors = [result.has_validation_errors(), result.has_errors()]
    if any(errors):
        task_result['result'] = "Error, " + errors.invalid_rows

    else:
        task_result['result'] = resource_icpdays.import_data(data, dry_run=False, use_transactions=True)
    
    return task_result

@app.task
def billed(billing_month=billing_month, billing_year=billing_year):
    task_result = {}

    df = utils.reconciliation.s_billed(billing_month=billing_month, billing_year=billing_year)
    cols = [f.name for f in reconciliation.models.Billed._meta.get_fields()][1:]

    data = Dataset(headers=cols)
    data.extend(df.to_records(index=True))
    resource_billed = reconciliation.resource.BilledResource()
    result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

    errors = [result.has_validation_errors(), result.has_errors()]
    if any(errors):
        task_result['result'] = "Error, " + errors.invalid_rows

    else:
        task_result['result'] = resource_billed.import_data(data, dry_run=False, use_transactions=True)
            
    return task_result

@app.task
def hhraggr(billing_month=billing_month, billing_year=billing_year):
    task_result = {}

    df = utils.reconciliation.s_hhraggr(billing_month=billing_month, billing_year=billing_year)
    cols = [f.name for f in reconciliation.models.HHRAggr._meta.get_fields()][1:]

    data = Dataset(headers=cols)
    data.extend(df.to_records(index=True))
    resource_hhraggr = reconciliation.resource.HHRAggrResource()
    result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

    errors = [result.has_validation_errors(), result.has_errors()]
    if any(errors):
        task_result['result'] = "Error, " + errors.invalid_rows

    else:
        task_result['result'] = resource_hhraggr.import_data(data, dry_run=False, use_transactions=True)
    
    return task_result