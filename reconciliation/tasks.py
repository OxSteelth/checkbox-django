from mysite.celery import app
from reconciliation.models import *
from reconciliation.resource import *
from network.models import *
from network.resource import *
from django.conf import settings

import pandas as pd
from tablib import Dataset
from django.db import connection
from utils.inputs import network
from utils.inputs.reconciliation import *
from utils.inputs.network import *
from utils.inputs.credentials import *

from django.db.models import Sum, Min, Max, Case, When
from django.db.models.functions import TruncDate
from django.db.models.functions.datetime import ExtractDay
from django.db.models.fields import DecimalField

import datetime
import pytz

# Billing and invoicing functions
def raiseInvoices(month, year):

    # Make sure all customers are on Xero
    json_response = XeroRequestsCustomers()
    print(json_response)

    contactlist = XeroRequestsContactList()

    # Preparing the invoice data
    fields = [
        'icp_identifier__customer_firstname',
        'icp_identifier__customer_lastname',
        'icp_identifier__icp_identifier',
        'icp_identifier__customer_category__retailpricecomponent__item_code',
    ]

    # query dataset for billing month and network
    qs = HalfHourReads.objects.filter(
        from_datetime__year=year,
        from_datetime__month=month,
        energy_flow_direction='X',          # Gifting generation for now
        )

    # Construct data frame
    qs = qs.values(*fields,)
    qs = qs.annotate(
        start_date=TruncDate(Min('from_datetime')),
        end_date=TruncDate(Max('to_datetime')),
        unit=Sum('consumption_value'),
        )

    qs = qs.annotate(
        invoice_amount = Case(
            When(icp_identifier__customer_category__retailpricecomponent__uom='CON', then=ExtractDay(TruncDate('end_date')) - ExtractDay(TruncDate('start_date')) + 1),
            When(icp_identifier__customer_category__retailpricecomponent__uom='KWH', then='unit'),
            output_field=DecimalField(),)
    )

    qs.order_by(*fields,)

    df = pd.DataFrame(list(qs))

    for i, val in enumerate(df.columns.values):
        col_name = val[max(0,val.rfind('__')):].replace('__','')
        df.columns.values[i] = col_name

    # Append 'For the period dd MMM YYYY to dd MMM YYYY' in the Description
    appendDf = df.groupby(['customer_firstname','customer_lastname','icp_identifier']).first()[['start_date','end_date']]      # find unique ContactID/icp_identifiers
    appendDf['Description'] = appendDf.apply(lambda x: '[ For the period ' + str(x['start_date'].strftime('%d %b %Y')) + ' to ' + str(x['end_date'].strftime('%d %b %Y')) + ' ]', axis=1)
    appendDf.reset_index(inplace=True)
    df.insert(0,'AccountCode','200')
    df = df.append(appendDf, ignore_index=True)
    df = df.sort_values(['icp_identifier','Description'], ascending=[False,False])
    df.reset_index(inplace=True)
    df['ContactID'] = df.apply(lambda x: str(contactlist[x['customer_firstname'] + ' ' + x['customer_lastname']]), axis=1)
    df.insert(0,'Type','ACCREC')
    df.insert(0,'Status','DRAFT')
    df.insert(0,'Date', (datetime.datetime(year,month,1).date() + pd.offsets.MonthEnd(0) + pd.DateOffset(days=1)).date())

    cols = ['Type','ContactID','icp_identifier','Status','item_code','Description','invoice_amount','AccountCode','Date']
    hdr = ['Type', 'ContactID', 'Reference', 'Status', 'ItemCode', 'Description', 'Quantity', 'AccountCode','Date']
    df = df[cols]
    df.columns = hdr

    # Upload to Xero
    json_response = XeroRequestsDraftInvoices(df)
    print(json_response)

    if json_response['Status']=='OK':
        result = 'Success'
    else:
        result = str(json_response['Status'])

    return result

def reconciliation_tasks(month, year):

	resultAll = {}

	# HHR VOLS
	df = s_hhrvols(billing_month=month, billing_year=year)
	tp = len(df.columns) + len(df.index.levels)
	cols = [f.name for f in HHRVols._meta.get_fields()][1:tp]
	cols.append(HHRVols._meta.get_fields()[-1].name)

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_hhrvols = HHRVolsResource()
	result = resource_hhrvols.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		resultAll['hhr_vols'] = result.invalid_rows

	else:
		result = resource_hhrvols.import_data(data, dry_run=False, use_transactions=True)
		resultAll['hhr_vols'] = result.totals

	# ICP DAYS
	df = s_icpdays(billing_month=month, billing_year=year)
	cols = [f.name for f in ICPDays._meta.get_fields()][1:]

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_icpdays = ICPDaysResource()
	result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		resultAll['icp_days'] = result.invalid_rows

	else:
		result = resource_icpdays.import_data(data, dry_run=False, use_transactions=True)
		resultAll['icp_days'] = result.totals

	# BILLED
	df = s_billed(billing_month=month, billing_year=year)
	cols = [f.name for f in Billed._meta.get_fields()][1:]

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_billed = BilledResource()
	result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		resultAll['billed'] = result.invalid_rows

	else:
		result = resource_billed.import_data(data, dry_run=False, use_transactions=True)
		resultAll['billed'] = result.totals

	# HHR AGGR
	df = s_hhraggr(billing_month=month, billing_year=year)
	cols = [f.name for f in HHRAggr._meta.get_fields()][1:]

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_hhraggr = HHRAggrResource()
	result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		resultAll['hhr_aggr'] = result.invalid_rows

	else:
		result = resource_hhraggr.import_data(data, dry_run=False, use_transactions=True)
		resultAll['hhr_aggr'] = result.totals

	return resultAll

def network_tasks(month, year):

	resultAll = {}

	for rec_participant in list(Customers.objects.all().values_list('network',flat=True).distinct()):
		
		df = s_eiep1(billing_month=month, billing_year=year, network=rec_participant)

		# Upload to database
		cols = [f.name for f in EIEP1._meta.get_fields()][1:]
		data = Dataset(headers=cols)
		data.extend(df.to_records(index=True))
		eiepResource = EIEP1Resource()
		result = eiepResource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

		errors = [result.has_validation_errors(), result.has_errors()]
		
		if any(errors):
			resultAll[rec_participant] = result.invalid_rows

		else:
			result = eiepResource.import_data(data, dry_run=False, use_transactions=True)
			resultAll[rec_participant] = result.totals
	
	return resultAll

# GET MEP EVENT FILES
@app.task
def getFromRM():
	result = {}
	key = 'reconciliation/from_rm'
	# Get all files from RM
	sftpResult = alt_sftp_get(host=host_rm, user=user_rm, password=pw_rm, remotepath='reconciliation/from_rm', savepath=key)
	result = sftpResult
	ls = [i for i in sftpResult.keys()]
	# record action in notifications
	if ls!=[]:
		for i,f in enumerate(ls):
			# For key GS reports from RM
			gsReports = ['ICPMISS', 'ICPMSUM', 'ICPCOMP', 'ICPCSUM', 'ESUPSUB', 'ACCYHHR', 'ACCYNHH']
			gsModels = [ICPMiss, ICPMSum, ICPComp, ICPCSum, ESupSub, Accy, Accy]
			gsResource = [ICPMissResource(), ICPMSumResource(), ICPCompResource(), ICPCSumResource(), ESupSubResource(), AccyResource(), AccyResource()]
			# Get content from file
			csv_obj = s3.get_object(Bucket=bucket, Key=key + '/' + f)
			body = csv_obj['Body']
			csv_string = body.read().decode('utf-8')
			# File description
			hdr = StringIO(csv_string).read().split('\n')[0].split(',')
			# Key values found in header
			fileType = hdr[1]
			if fileType=='RMERR' or f.endswith(".err"):
				fileCreationDateTime = datetime.datetime.strptime(hdr[6], '%d/%m/%Y %H:%M:%S')
				body = StringIO(csv_string).read().split('\n')[1]
				fileComment = body

			elif fileType=='RMACK' or f.endswith(".ack"):
				fileCreationDateTime = hdr[6]		# DD/MM/YYYY HH:MM:SS
				fileCreationDateTime = datetime.datetime.strptime(str(fileCreationDateTime), '%d/%m/%Y %H:%M:%S')

				timezone = pytz.timezone(settings.TIME_ZONE)
				fileCreationDateTime = timezone.localize(fileCreationDateTime)

				fileComment = hdr[2]	# File name

			else:
				fileCreationDate = hdr[4]		# DD/MM/YYYY
				fileCreationTime = hdr[5]		# HH:MM:SS

				fileCreationDateTime = datetime.datetime.strptime(str(fileCreationDate) + ' ' + str(fileCreationTime), '%d/%m/%Y %H:%M:%S')
				timezone = pytz.timezone(settings.TIME_ZONE)
				fileCreationDateTime = timezone.localize(fileCreationDateTime)

				noRecords = hdr[7]
				fileComment = fileType
			
			# If file is in list of types of GS reports
			if fileType in gsReports:
				gsModels[gsReports.index(fileType)].objects.all().delete()
				# Prepare dataset
				cols = [f.name for f in gsModels[gsReports.index(fileType)]._meta.get_fields()][1:]
				data, data_import = Dataset(headers=cols), Dataset()
				data_import = data_import.load(csv_string.split('\n')[1:], format='csv', headers=None)
				data.extend(data_import)
				# Import data on dry run
				resourceObj = gsResource[gsReports.index(fileType)]
				importResult = resourceObj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True, collect_failed_rows=True)

				errors = [importResult.has_validation_errors(), importResult.has_errors()]
				if any(errors):
					result[f] = ['Errors found in dry run import']
				else:
					# Import data for real
					importResult = resourceObj.import_data(data, dry_run=False, raise_errors=True, use_transactions=True, collect_failed_rows=True)
					if f not in result:
						result[f] = list()
					result[f].append({'UploadStatus': importResult.totals})
					
			elif fileType=='RMERR':
				addrow = ReconciliationNotifications(
								date_received=fileCreationDateTime,
								filepath=key + '/',
								filename=f,
								comment=fileComment)
				addrow.save()

			elif fileType=='RMACK':
				addrow = ReconciliationNotifications(
								date_received=fileCreationDateTime,
								filepath=key + '/',
								filename=f,
								comment=fileComment)
				addrow.save()
		
		files = len(ls)
		result['TaskResult'] = [str(files) + ' file(s) added']

	return result

@app.task
def monthEndBilling():

	result = {}

	# Prepare invoice for previous month
	month = int((datetime.date.today().replace(day=1) + datetime.timedelta(days=-1)).month)
	year = int((datetime.date.today().replace(day=1) + datetime.timedelta(days=-1)).year)
	
	invoiceResult = raiseInvoices(month=month, year=year)
	result['Billing'] = invoiceResult

	if invoiceResult=='Success':
		
		try:
			reconciliation_results = reconciliation_tasks(month=month, year=year)
			result['RM'] = reconciliation_results
			network_results = network_tasks(month=month, year=year)
			result['EIEP'] = network_results

		except Exception as e:
			result['Error_Rec'] = str(e)

	else:
		result['Error_Billing'] = str('Failed to raise invoices')

	return result
