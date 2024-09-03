from numpy import NaN
from mysite.celery import app
from reconciliation.models import *
from reconciliation.resource import *
from network.models import *
from network.resource import *
from django.conf import settings

import pandas as pd
from tablib import Dataset
from utils.inputs import network
from utils.inputs.reconciliation import *
from utils.inputs.network import *
from utils.inputs.credentials import *

from django.db.models import F, Q, Sum, Min, Max, Case, When, Count, Value
from django.db.models.functions import TruncDate, TruncMonth
from django.db.models.functions.datetime import ExtractDay
from django.db.models.fields import DecimalField, DateField

import datetime
import pytz
from reconciliation.forms import *

# GENERIC FUNCTIONS
def raise_invoices(month, year, icp=[]):

	# Make sure all customers are on Xero
	json_response = XeroRequestsCustomers()
	print(json_response)

	contactlist = XeroRequestsContactList()

	# Preparing the invoice data
	fields = [
		'icp_identifier__customer_profile__customer_name',
		'icp_identifier__customer_profile__customer_firstname',
		'icp_identifier__customer_profile__customer_lastname',
		'icp_identifier__icp_identifier',
		'icp_identifier__customer_category__retailpricecomponent__item_code',
	]

	# query dataset for billing month and network
	qs = HalfHourReads.objects.filter(
		from_datetime__year=year,
		from_datetime__month=month,
		energy_flow_direction='X',          # Gifting generation for now
		)
	
	if icp:
		qs = qs.filter(icp_identifier_id__icp_identifier__in=icp)	# Filter by icp if provided

	# Construct data frame
	qs = qs.values(*fields,)
	qs = qs.annotate(
		start_date=TruncDate(Min('from_datetime')),
		end_date=TruncDate(Max('to_datetime')),
		unit = Case(
			When(Q(end_date__gte = F('icp_identifier__finalled_date')) & Q(icp_identifier__start_date__isnull = False) & Q(icp_identifier__finalled_date__isnull = False), then=Sum('consumption_value', filter=( Q(from_datetime__date__lte=F('icp_identifier__finalled_date')) & Q(from_datetime__date__gte=F('icp_identifier__start_date')) ) )),
			When(Q(end_date__lt = F('icp_identifier__finalled_date')) & Q(icp_identifier__start_date__isnull = False) & Q(icp_identifier__finalled_date__isnull = False), then=Sum('consumption_value')),
			When(Q(icp_identifier__start_date__isnull = False) & Q(icp_identifier__finalled_date__isnull = True), then=Sum('consumption_value', filter=Q(from_datetime__date__gte=F('icp_identifier__start_date')) )),
			When(Q(icp_identifier__start_date__isnull = True) & Q(icp_identifier__finalled_date__isnull = False), then=Sum('consumption_value', filter=Q(from_datetime__date__lte=F('icp_identifier__finalled_date')))),
			When(Q(icp_identifier__start_date__isnull = True) & Q(icp_identifier__finalled_date__isnull = True), then=Sum('consumption_value')),
		),
		)
	# Filter to subset of month if customer start and end dates are within month
	qs = qs.annotate(
		start_date = Case(
            When(start_date__lte = F('icp_identifier__start_date'), then=F('icp_identifier__start_date')),
			When(start_date__gt = F('icp_identifier__start_date'), then='start_date'),
			When(Q(icp_identifier__start_date__isnull = True), then='start_date'),
        ),
		end_date = Case(
            When(Q(end_date__gte = F('icp_identifier__finalled_date')), then=F('icp_identifier__finalled_date')),
            When(Q(end_date__lt = F('icp_identifier__finalled_date')), then='end_date'),
			When(Q(icp_identifier__finalled_date__isnull = True), then='end_date')
        ),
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
	appendDf = df
	appendDf.reset_index(inplace=True)
	appendDf = df.groupby(['customer_name','icp_identifier']).first()[['start_date','end_date']]      # find unique ContactID/icp_identifiers
	# appendDf is list of unique rows, columns inc. customer_name, icp_identifier, start_date, end_date
	appendDf['Description'] = appendDf.apply(lambda x: '[ For the period ' + str(x['start_date'].strftime('%d %b %Y')) + ' to ' + str(x['end_date'].strftime('%d %b %Y')) + ' ]', axis=1)
	appendDf.reset_index(inplace=True)
	df.insert(0,'AccountCode','200')
	df = df.append(appendDf, ignore_index=True)
	df = df.sort_values(['icp_identifier','Description'], ascending=[False,False])
	df.reset_index(inplace=True)
	# df['customer_name'] = df.apply(lambda x: str(x['customer_firstname'] + ' ' + x['customer_lastname']) if pd.isna(x['customer_name']) else str(x['customer_name']), axis=1)
	df['ContactID'] = df.apply(lambda x: str(contactlist[x['customer_name']]), axis=1)
	df.insert(0,'Type','ACCREC')
	df.insert(0,'Status','DRAFT')
	df.insert(0,'Date', (datetime.datetime.today().date()))		# sets invoice date as 'today'
	# optional field but needed in order to bulk approve in Xero
	intra_due_date = (datetime.datetime.today().date().replace(day=20) - datetime.datetime.today().date()).days
	if intra_due_date <= 7:
		due_date = (datetime.datetime.today().date() + pd.DateOffset(months=1)).date().replace(day=20)
	elif intra_due_date > 7:
		due_date = datetime.datetime.today().date().replace(day=20)
	df.insert(0,'DueDate', due_date)		# sets invoice due date as 20th of month of invoice date unless within 7 days of invoice date
	# End
	cols = ['Type','ContactID','icp_identifier','Status','item_code','Description','invoice_amount','AccountCode','Date','DueDate']
	hdr = ['Type', 'ContactID', 'Reference', 'Status', 'ItemCode', 'Description', 'Quantity', 'AccountCode','Date','DueDate']
	df = df[cols]
	df.columns = hdr

	# Upload to Xero
	json_response = XeroRequestsDraftInvoices(df)
	print(json_response)

	if json_response['Status']=='OK':
		result = 'OK'
	else:
		result = str(json_response['Status'])

	return json_response

def create_submission_files(month, year):

	submission_result = {}

	# HHR VOLS
	df = s_hhrvols(billing_month=month, billing_year=year)
	try:
		tp = len(df.columns) + len(df.index.levels)
	except:
		tp = len(df.columns)
	cols = [f.name for f in HHRVols._meta.get_fields()][1:tp]
	cols.append(HHRVols._meta.get_fields()[-1].name)

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_hhrvols = HHRVolsResource()
	result = resource_hhrvols.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		submission_result['hhr_vols'] = result.invalid_rows

	else:
		result = resource_hhrvols.import_data(data, dry_run=False, use_transactions=True)
		submission_result['hhr_vols'] = result.totals

	# ICP DAYS
	df = s_icpdays(billing_month=month, billing_year=year)
	cols = [f.name for f in ICPDays._meta.get_fields()][1:]

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_icpdays = ICPDaysResource()
	result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		submission_result['icp_days'] = result.invalid_rows

	else:
		result = resource_icpdays.import_data(data, dry_run=False, use_transactions=True)
		submission_result['icp_days'] = result.totals

	# BILLED
	df = s_billed(billing_month=month, billing_year=year)
	cols = [f.name for f in Billed._meta.get_fields()][1:]

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_billed = BilledResource()
	result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		submission_result['billed'] = result.invalid_rows

	else:
		result = resource_billed.import_data(data, dry_run=False, use_transactions=True)
		submission_result['billed'] = result.totals

	# HHR AGGR
	df = s_hhraggr(billing_month=month, billing_year=year)
	cols = [f.name for f in HHRAggr._meta.get_fields()][1:]

	data = Dataset(headers=cols)
	data.extend(df.to_records(index=True))
	resource_hhraggr = HHRAggrResource()
	result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		submission_result['hhr_aggr'] = result.invalid_rows

	else:
		result = resource_hhraggr.import_data(data, dry_run=False, use_transactions=True)
		submission_result['hhr_aggr'] = result.totals

	return submission_result

def create_eiep_files(month, year, file_status):

	task_result = {}

	for rec_participant in list(Customers.objects.all().values_list('network',flat=True).distinct()):

		# (1) Prepare EIEP1 file
		task_result['EIEP1'] = {}
		df = s_eiep1(billing_month=month, billing_year=year, network=rec_participant, file_status=file_status)
		cols = [f.name for f in EIEP1._meta.get_fields()][1:]
		data = Dataset(headers=cols)
		data.extend(df.to_records(index=True))
		eiepResource = EIEP1Resource()
		result = eiepResource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

		errors = [result.has_validation_errors(), result.has_errors()]
		
		if any(errors):
			task_result['EIEP1'][rec_participant] = result.invalid_rows
		else:
			result = eiepResource.import_data(data, dry_run=False, use_transactions=True)
			task_result['EIEP1'][rec_participant] = result.totals

		# (2) Prepare EIEP4 file
		task_result['EIEP4'] = {}
		df = s_eiep4(billing_month=month, billing_year=year, network=rec_participant, file_status=file_status)
		cols = [f.name for f in EIEP4._meta.get_fields()][1:]
		data = Dataset(headers=cols)
		data.extend(df.to_records(index=False))
		eiepResource = EIEP4Resource()
		result = eiepResource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

		errors = [result.has_validation_errors(), result.has_errors()]

		if any(errors):
			task_result['EIEP4'][rec_participant] = result.invalid_rows
		else:
			result = eiepResource.import_data(data, dry_run=False, use_transactions=True)
			task_result['EIEP4'][rec_participant] = result.totals

	return task_result

def send_rm(month, year, comment):

	send_result = {}
	# 1	Send HHRVOLS
	ref = comment

	qs = HHRVols.objects.filter(
		date__month=month,
		date__year=year,
	)

	if qs.count() > 0:
		all_fields = [f.name for f in HHRVols._meta.get_fields()]

		qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
		df = pd.DataFrame(list(qs_file), dtype=str)
		df['date'] = pd.to_datetime(df['date'])
		billing_month = min(df['date']).month
		billing_year = min(df['date']).year
		df['date'] = df['date'].dt.strftime('%d/%m/%Y')

		data, ts = add_header_rm(trader=trader, process_identifier='HHRVOLS', data=df, ref=str(ref))

		s_filename = trader + '_' + 'E' + '_' + \
			'NZRM' + '_' + 'HHRVOLS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
				+ ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

		# Send to SFTP
		upload_rm(
			data=data,
			s_filename=s_filename,
			host=host_rm,
			user=user_rm,
			pk=pk_rm,
			pw=None,
			port=port_rm,                  
			sftp_dir='reconciliation/to_rm',
			save_dir='archive_sent/to_rm'
			)
		send_result['HHRVols'] = "Sent {} records to RM via SFTP".format(qs.count())
		# qs.delete()     # retain eiep records after sending for new revisions
	
	else:
		send_result['HHRVols'] = "INFO: No data to send"


	# 2 Send ICPDAYS
	ref = comment
	qs = ICPDays.objects.filter(
		consumption_period=(str(month).zfill(2) + '/' + str(year)),
	)

	if qs.count() > 0:

		all_fields = [f.name for f in ICPDays._meta.get_fields()]
		billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
		billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

		qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
		df = pd.DataFrame(list(qs_file), dtype=str)

		data, ts = add_header_rm(trader=trader, process_identifier='ICPDAYS', data=df, ref=str(ref))

		s_filename = trader + '_' + 'E' + '_' + \
			'NZRM' + '_' + 'ICPDAYS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
				+ ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

		# Send to SFTP
		upload_rm(
			data=data,
			s_filename=s_filename,
			host=host_rm,
			user=user_rm,
			pk=pk_rm,
			pw=None,
			port=port_rm,                  
			sftp_dir='reconciliation/to_rm',
			save_dir='archive_sent/to_rm'
			)
		send_result['ICPDays'] = "Sent {} records to RM via SFTP".format(qs.count())
		# qs.delete()     # retain eiep records after sending for new revisions

	else:
		send_result['ICPDays'] = "INFO: No data to send"

	# 3 Send BILLED
	ref = comment
	qs = Billed.objects.filter(
		consumption_period=(str(month).zfill(2) + '/' + str(year)),
	)
	
	if qs.count() > 0:

		all_fields = [f.name for f in Billed._meta.get_fields()]
		billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
		billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

		qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
		df = pd.DataFrame(list(qs_file), dtype=str)

		data, ts = add_header_rm(trader=trader, process_identifier='BILLED', data=df, ref=str(ref))

		s_filename = trader + '_' + 'E' + '_' + \
			'NZRM' + '_' + 'BILLED' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
				+ ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

		# Send to SFTP
		upload_rm(
			data=data,
			s_filename=s_filename,
			host=host_rm,
			user=user_rm,
			pk=pk_rm,
			pw=None,
			port=port_rm,                  
			sftp_dir='reconciliation/to_rm',
			save_dir='archive_sent/to_rm'
			)
		send_result['Billed'] = "Sent {} records to RM via SFTP".format(qs.count())
		# qs.delete()     # retain eiep records after sending for new revisions
		
	else:
		send_result['Billed'] = "INFO: No data to send"

	# 4	HHRAggr
	ref = comment
	qs = HHRAggr.objects.filter(
		consumption_period = (str(month).zfill(2) + '/' + str(year)),
	)

	if qs.count() > 0:

		all_fields = [f.name for f in HHRAggr._meta.get_fields()]
		billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
		billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

		qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
		df = pd.DataFrame(list(qs_file), dtype=str)

		data, ts = add_header_rm(trader=trader, process_identifier='HHRAGGR', data=df, ref=str(ref))

		s_filename = trader + '_' + 'E' + '_' + \
			'NZRM' + '_' + 'HHRAGGR' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
				+ ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

		# Send to SFTP
		upload_rm(
			data=data,
			s_filename=s_filename,
			host=host_rm,
			user=user_rm,
			pk=pk_rm,
			pw=None,
			port=port_rm,                  
			sftp_dir='reconciliation/to_rm',
			save_dir='archive_sent/to_rm'
			)
		send_result['HHRAggr'] = "Sent {} records to RM via SFTP".format(qs.count())
		# qs.delete()     # retain eiep records after sending for new revisions

	else:
		send_result['HHRAggr'] = "INFO: No data to send"

	# End of models

	return send_result

def send_eiep(month, year, network):
	send_result = {}

	# Send EIEP1 to Registry
	qs = EIEP1.objects.filter(
		start_date__month=month,
		start_date__year=year,
		network_participant=network,
	)

	if qs.count() > 0:
		
		# Retrieve fields in order of intended output
		all_fields = [
			[f.name for f in EIEP1._meta.get_fields()][1],
			'icp_identifier__icp_identifier']
		all_fields += [f.name for f in EIEP1._meta.get_fields()][3:]
		qs.order_by('-report_month',)

		qs_file = qs.values_list(*all_fields)
		df = pd.DataFrame(list(qs_file), dtype=str)

		# Formatting date and meter_read_status columns 
		for i in range(2,4):
			df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
			df.iloc[:,i] = df.iloc[:,i].dt.strftime('%d/%m/%Y')

		# Header record
		ts = datetime.datetime.now()
		billing_cycle = list(qs.annotate(label=TruncMonth('start_date')).values_list('label', flat=True).distinct())[0]
		billing_month = billing_cycle.month
		billing_year = billing_cycle.year

		file_type = 'ICPMMRM'
		eiep_version = 11.1
		sender = trader
		sent_on_behalf = trader
		recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
		report_run_date_hdr = ts.strftime("%d/%m/%Y")
		report_run_date_fn = ts.strftime("%Y%m%d")
		report_run_time = ts.strftime('%H:%M:%S')
		unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
		detail_records = len(qs.values_list('detail_record_type', flat=True))
		report_period_start = min(qs.values_list('start_date', flat=True)).strftime("%d/%m/%Y")
		report_period_end = max(qs.values_list('end_date', flat=True)).strftime("%d/%m/%Y")
		report_month = str(billing_year) + str(billing_month).zfill(2)
		utility_type = 'E'     # E, electricity
		file_status = 'X'

		hdr = ['HDR',
			file_type, eiep_version, sender, sent_on_behalf, recipient_participant,
			report_run_date_hdr, report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
			report_month, utility_type, file_status
			]

		# Creating data object
		data = df.values.tolist()
		data.insert(0, hdr)

		# Constructing filename and upload
		s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
			file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

		# Send to SFTP
		upload(data=data,s_filename=s_filename,host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst,)
		send_result['EIEP1'] = "Sent {} records to Registry via SFTP".format(qs.count())
		# qs.delete()     # retain eiep records after sending for new revisions
	
	else:
		send_result['EIEP1'] = "INFO: No data to send"

	return send_result

# PERIODIC TASKS
@app.task
def get_from_rm():

	result = {}
	ls = []
	key = 'reconciliation/from_rm'
	# Get all files from RM
	ls = getfiles_rm(ls=ls,host=host_rm,user=user_rm,pk=pk_rm,pw=None,port=port_rm,remotepath='reconciliation/from_rm',key=key)
	files = len(ls)
	result['from_rm'] = [str(files) + ' files have been added']
	
	# record action in notifications
	if ls!=[]:
		for l in ls:
			ts, f, remotepath = l
			# For key GS reports from RM
			gs_dict = {
				'ICPMISS': {'model': ICPMiss, 'resource': ICPMissResource()},
				'ICPMSUM': {'model': ICPMSum, 'resource': ICPMSumResource()},
				'ICPCOMP': {'model': ICPComp, 'resource': ICPCompResource()},
				'ICPCSUM': {'model': ICPCSum, 'resource': ICPCSumResource()},
				'ESUPSUB': {'model': ESupSub, 'resource': ESupSubResource()},
				'ACCYHHR': {'model': Accy, 'resource': AccyResource()},
				'ACCYNHH': {'model': Accy, 'resource': AccyResource()}
			}
			# Get content from file
			csv_obj = s3.get_object(Bucket=bucket, Key=key + '/' + f)
			body = csv_obj['Body']
			csv_string = body.read().decode('utf-8')
			# File description
			hdr = StringIO(csv_string).read().split('\n')[0].split(',')
			# Key values found in header
			file_type = hdr[1]
			if file_type=='RMERR' or f.endswith(".err"):
				file_creation_dt = datetime.datetime.strptime(hdr[6], '%d/%m/%Y %H:%M:%S')
				body = StringIO(csv_string).read().split('\n')[1]
				fileComment = body

			elif file_type=='RMACK' or f.endswith(".ack"):
				file_creation_dt = hdr[6]		# DD/MM/YYYY HH:MM:SS
				file_creation_dt = datetime.datetime.strptime(str(file_creation_dt), '%d/%m/%Y %H:%M:%S')

				timezone = pytz.timezone(settings.TIME_ZONE)
				file_creation_dt = timezone.localize(file_creation_dt)

				fileComment = hdr[2]	# File name
			else:
				file_creation_dt = datetime.datetime.strptime(str(hdr[4]) + ' ' + str(hdr[5]), '%d/%m/%Y %H:%M:%S')
				timezone = pytz.timezone(settings.TIME_ZONE)
				file_creation_dt = timezone.localize(file_creation_dt)

				noRecords = hdr[7]
				fileComment = file_type
			
			# If file is in list of types of GS reports
			if file_type in gs_dict.keys():
				# gs_list[file_type]['model'].objects.all().delete()	# deletes all historical records
				# Prepare dataset
				cols = [f.name for f in gs_dict[file_type]['model']._meta.get_fields()][1:]
				data, data_import = Dataset(headers=cols), Dataset()
				data_import = data_import.load(csv_string.split('\n')[1:], format='csv', headers=None)
				data.extend(data_import)
				# Import data on dry run
				resource_obj = gs_dict[file_type]['resource']
				import_result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True, collect_failed_rows=True)

				errors = [import_result.has_validation_errors(), import_result.has_errors()]
				if any(errors):
					result[f] = ['Errors found in dry run import']
				else:
					# Import data for real
					import_result = resource_obj.import_data(data, dry_run=False, raise_errors=True, use_transactions=True, collect_failed_rows=True)
					if f not in result:
						result[f] = list()
					result[f].append({'upload_status': import_result.totals})
					
			elif file_type=='RMERR':
				addrow = ReconciliationNotifications(
								date_received=file_creation_dt,
								filepath=key,
								filename=f,
								comment=fileComment)
				addrow.save()

			elif file_type=='RMACK':
				addrow = ReconciliationNotifications(
								date_received=file_creation_dt,
								filepath=key,
								filename=f,
								comment=fileComment)
				addrow.save()
		
		files = len(ls)
		result['task_result'] = [str(files) + ' file(s) added']

	return result

@app.task
def month_end():
	# runs (1) draft invoicing, (2) creation of submission files to RM, (3) creation of EIEP files for Network Operators 
	result = {}

	# Prepare invoice for previous month
	month = int((datetime.date.today().replace(day=1) + datetime.timedelta(days=-1)).month)
	year = int((datetime.date.today().replace(day=1) + datetime.timedelta(days=-1)).year)
	
	json_response = raise_invoices(month=month, year=year)
	result['billing'] = str(json_response['Status'])

	if result['billing']=='OK':
		
		try:
			submission_result = create_submission_files(month=month, year=year)
			result['rec_submissions'] = submission_result

			network_result = create_eiep_files(month=month, year=year, file_status='I')
			result['eiep'] = network_result

		except Exception as e:
			result['ErrType'] = {}
			result['ErrType']['reconciliation'] = str(e)
			raise

	else:
		result['ErrType'] = {}
		result['ErrType']['billing'] = str('Could not run reconciliation. Failed to raise invoices')

	return result

@app.task
def create_revisions():
	# (1) Creates revision submission files for RM, (2) creation of EIEP files for Network Operators for corresponding Revision Months
	# R1, R3, R7, R14 - provided to RM by 4PM on 13th business day each month, to network operators between 13th business day of current month and 5PM on 5th business day of following month
	result = {}

	# Create appropriate revision months
	CONSUMPTION_MONTH_CHOICES = month_choices_revisions()
	for x,y in CONSUMPTION_MONTH_CHOICES[2:]:

		month = int(x.month)
		year = int(x.year)
	
		try:
			submission_result = create_submission_files(month=month, year=year)
			result['rec_submissions'] = {}
			result['rec_submissions'][y] = submission_result

			# Stopped auto-create of EIEP revisions. Changes to pricing codes for individual ICPs causes CheckBox to creates duplicate entries.
   			# Auto-send then sends duplicate EIEP records to network operators as CheckBox can't differentiate old vs new (updated) pricing code for a given consumption month
			# Process is to manually compare HHR reads for any estimates, and update any changes to EIEP estimates before sending final revisions through
			# Auto-send of revisions can still be used but user will need to check that updated EIEP submissions are being sent before confirming 
			# network_result = create_eiep_files(month=month, year=year, file_status='R')
			# result['eiep'] = {}
			# result['eiep'][y] = network_result

		except Exception as e:
			result['ErrType'] = {}
			result['ErrType'][y] = str(e)
			raise

	return result

@app.task
def send_revisions():
	result = {}

	CONSUMPTION_MONTH_CHOICES = month_choices_revisions()
	for x,y in CONSUMPTION_MONTH_CHOICES[2:]:

		month = int(x.month)
		year = int(x.year)
		r_value = y.split(',')[0]
		period = y.split(',')[1]

		try:
			run_result = send_rm(month, year, r_value + ' revision')
			result['RM, ' + y] = run_result

			for code, name in NETWORK_CODES:
				run_result = send_eiep(month=month, year=year, network=code)
				result[code + ', ' + y] = run_result

		except Exception as e:
			result['ERROR'] = {}
			result['ERROR'][y] = str(e)
			raise

	return result