from customers.resource import CustomerInvoicesResource
import pandas as pd
import pexpect
# import wexpect
from django.db.models.functions import TruncDate
from reconciliation.models import *
import customers.models
from datetime import date
import datetime
from django.db.models import Sum, Count

import csv
import sys
import os
import gzip
import zipfile as zipfile
from io import BytesIO
from io import StringIO
import shutil
from tablib import Dataset

from utils.inputs.credentials import *
from utils.inputs.xerorequests import *

# RM: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
# pk_rm = os.path.join(os.path.dirname(__file__), "nzx_ec2_key")
# port_rm = 22
# pysftp.Connection(host_rm, username=user_rm, private_key=pk_rm, port=port_rm, cnopts = cnopts)

host_rm = 'sftp1.energy.nzx.com'
user_rm = 'tttlsftp'
pw_rm = r'"P-Y(>4,U$ib'

s3 = boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively

def add_header(trader, process_identifier, data, ref, recipient='NZRM'):
	data = [[y for y in x if pd.notna(y)] for x in data.values.tolist()]	# ignores all None from list
	ts = datetime.datetime.now()
	hdr = ['HDR', process_identifier, trader, recipient, ts.strftime("%d/%m/%Y"),
			ts.strftime('%H:%M:%S'), 'TPR', len(data), ref]
	data.insert(0, hdr)
	return data, ts

def alt_sftp_get(host, user, password, remotepath='reconciliation/from_rm', savepath='reconciliation/from_rm'):

	result = {}
	ec2_path = r'tmp'
	# if not os.path.isdir('/' + ec2_path + '/'):
	# 	ec2_path = r'utils'

	# Spawn sftp client
	# try:
	# 	p = wexpect.spawn('sftp %s@%s' %(user,host))		# WARNING: replace with pexpect in linux
	# except:
	p = pexpect.spawn('sftp %s@%s' %(user,host))
	p.logfile = sys.stdout
	x = p.expect(['(?i)yes/no', '(?i)password:'])
	if x==0:
		p.sendline('yes')
		p.expect('(?i)password:')
		x = p.sendline(password)
	elif x==1:
		x = p.sendline(password)
	x = p.expect(["(?i)Permission denied","(?i)sftp> "])
	if x==0:
		print('Permission denied with password: ' + password)
		ls, result['SFTP connection'] = [], ['Permission denied with password: ' + password]
	elif x==1:
		print('Connected successfully to SFTP')
		# Get list of files
		p.sendline('ls' + ' ' + remotepath)
		p.expect('sftp> ')
		ls = [os.path.basename(a).decode('utf-8') for a in p.before.split()[2:]]
		# Get list of old RM files
		s3 = boto3.client('s3')
		paginator = s3.get_paginator('list_objects_v2')
		pages = paginator.paginate(Bucket=bucket, Prefix=savepath)

		ls_old = []
		for page in pages:
			if 'Contents' in page:
				for item in page['Contents']:
					files = item['Key'].split(savepath + "/")[1]	# uses '/' as separator for items in list
					if files!='': ls_old.append(files)

		ls = [i for i in ls if i.strip('.gz') not in ls_old]

		# Download new files from list, ls
		if ls:
			for f in ls:
				try:
					print('adding ' + f)
					p.sendline('get -p ' + remotepath + '/' + f + ' ' + '/' + ec2_path + '/')
					p.expect('100%')
					print(f + ' added', p.before, p.after)
					# p.sendline('rm ' + remotepath + '/' + f)		# no permissions to remove
					# print(f + ' removed from server: ', p.before, p.after)
					# result[f] = ['File fetched from server']
				except Exception as e:
					result[f] = [str(e)]
					raise

			p.expect('sftp> ')
			p.sendline('exit')
			if p.isalive() == True:
				p.close()

			for f in ls:
				try:
					localfile = '/' + ec2_path + '/' + f
					# Get timestamp
					statbuf = os.stat(localfile)
					ts = datetime.datetime.fromtimestamp(statbuf.st_mtime).strftime('%Y-%m-%dT%H:%M:%S%z')
					# if a single file is archived in .gz format
					if f.endswith(".gz"):
						with open(localfile.strip('.gz'), 'wb+') as fp:
							with gzip.open(localfile, "rb") as fi:
								bindata = fi.read()
								fp.write(bindata)
						# Upload and remove unzipped and zipped files
						os.remove(localfile)
						s3.upload_file(localfile.strip('.gz'), bucket, savepath + '/' + f.strip('.gz'))
						os.remove(localfile.strip('.gz'))
						result[f.strip('.gz')] = [ts, savepath + '/' + f.strip('.gz'), 'File successfully added']
					# if one or more files are zipped
					elif zipfile.is_zipfile(localfile):
						z = zipfile.ZipFile(localfile)
						for file in [i for i in z.namelist() if i not in ls_old]:
							filename = z.getinfo(file).filename
							s3.upload_fileobj(z.open(file), bucket, savepath + '/'+ filename)
							result[filename] = [ts, savepath + '/'+ filename, 'File successfully added']
						# Remove zip file
						os.remove(localfile)
					# if the file is unarchived
					else:
						# Upload the file straight to s3
						s3.upload_file(localfile, bucket, savepath + '/' + f)
						result[f] = [ts, savepath + '/' + f, 'File successfully added']
						os.remove(localfile)
				except Exception as e:
					result[f].append(str(e))
					raise

		return result


def alt_sftp_put(host, user, password, data, s_filename, remotepath='reconciliation/to_rm'):

	result = {}
	ec2_path = r'tmp'

	# Create file on ec2 instance
	loc = '/' + ec2_path + '/' + s_filename

	output = StringIO()
	writer = csv.writer(output, delimiter=',')
	writer.writerows(data)

	# Archiving to s3 bucket
	flo = BytesIO(output.getvalue().encode())
	flo.seek(0)
	s3.upload_fileobj(flo, bucket, 'archive_sent' + '/' + 'to_rm' + '/' + s_filename)

	# Sending to sftp
	flo = BytesIO(output.getvalue().encode())
	flo.seek(0)

	with open(loc, 'wb+') as fd:
		shutil.copyfileobj(flo, fd)

	p = pexpect.spawn('sftp %s@%s' %(user,host))
	x = p.expect(['(?i)yes/no', '(?i)password:'])
	if x==0:
		p.sendline('yes')
		p.expect('(?i)password:')
		x = p.sendline(password)
	elif x==1:
		x = p.sendline(password)
	x = p.expect(["(?i)Permission denied","(?i)sftp> "])
	if x==0:
		print('Permission denied with password: ' + password)
		result[s_filename] = ['Permission denied with password: ' + password]
	elif x==1:
		print('Connected successfully to SFTP')
		result['Connection'] = ['Success']

		# Upload file to sftp dir 'reconciliation/to_rm'
		try:
			p.sendline('put ' + '/' + ec2_path + '/' + s_filename + ' ' + remotepath + '/')
			p.expect('100%')
			print('File uploaded successfully: ', s_filename, p.before, p.after)
			result[s_filename] = [p.before, p.after]
			p.sendline('exit')
		
			if p.isalive() == True:
				p.close()

			os.remove('/' + ec2_path + '/' + s_filename)
		
		except Exception as e:
			result[s_filename] = [str(e)]
			raise

	return result
		

# RECONCILIATION METHODS
def s_hhrvols(billing_month, billing_year):

	fields = ['icp_identifier__poc__rgst_poc',
		'icp_identifier__price_category_code__network',
		'icp_identifier__rec_type',
		'icp_identifier__profiles',
		'icp_identifier__loss_category_code__loss_category_code',
		'energy_flow_direction',
		'icp_identifier__dedicated_nsp',
		'from_datetime',
		'interval_number',
	]

	qs = customers.models.HalfHourReads.objects.filter(from_datetime__year=billing_year, from_datetime__month=billing_month)
	qs = qs.values(*fields)      # note * unpacks arguements from list, ** unpacks a dict
	qs = qs.annotate(total=Sum('consumption_value'))
	df = pd.DataFrame(list(qs), dtype=str)

	if len(df) > 0:
		df.iloc[:,-1] = pd.to_numeric(df.iloc[:,-1])
		df.total = df.total.round(2)		# rounds all values in column to 2 decimals, consistent with Reconsiliation Manager Functional Specifications
		df.iloc[:,-2] = df.iloc[:,-2].astype(int)
		df.iloc[:,-3] = pd.to_datetime(df.iloc[:,-3]).apply(lambda x: x.date())

		df = df.pivot_table(index=fields[:-1],
			columns=['interval_number'], values='total', fill_value=None)
		df = df.where(pd.notnull(df), None)
		df.reset_index(inplace=True)
		
		df.insert(3, 'trader', trader)
		df['checksum'] = df.iloc[:,9:].sum(axis=1)

		df = df.set_index(list(df.iloc[:,:8].columns))
	else:
		df = pd.DataFrame(columns=[f.name for f in HHRVols._meta.get_fields() if f.name not in ['id']])

	return df


def s_icpdays(billing_month, billing_year):

	# Note: AV-110 includes only ICPs with installation types of 'Load' or 'Both' (refer to RM Functional Specs, AV-110) so must have export flow
	qs = customers.models.HalfHourReads.objects.filter(
		from_datetime__year=billing_year,
		from_datetime__month=billing_month,
		energy_flow_direction='X',
		)
	qs = qs.values(
		'icp_identifier__icp_identifier',
		'icp_identifier__poc__rgst_poc',
		'icp_identifier__price_category_code__network',
		'icp_identifier__submission_type',
		date=TruncDate('from_datetime'),
		)
	# group by icp identifier and count icp days
	qs = qs.values(
		'icp_identifier__icp_identifier',
		'icp_identifier__poc__rgst_poc',
		'icp_identifier__price_category_code__network',
		'icp_identifier__submission_type',
		).annotate(icp_days=Count('date', distinct=True))
	
	df = pd.DataFrame(list(qs), dtype=str)
	
	if len(df) > 0:
		df['icp_days'] = pd.to_numeric(df['icp_days'])
		df = df.groupby(by=['icp_identifier__poc__rgst_poc','icp_identifier__price_category_code__network','icp_identifier__submission_type'], axis=0).sum()
		df.reset_index(inplace=True)
		df.insert(2, 'consumption_period', str(billing_month).zfill(2) + '/' + str(billing_year))
		df.insert(4, 'trader', trader)
		df = df.set_index(list(df.iloc[:,:4].columns))
	else:
		df = pd.DataFrame(columns=[f.name for f in ICPDays._meta.get_fields()][1:])

	return df


def s_billed(billing_month, billing_year):

	offset_date = (datetime.datetime(billing_year, billing_month, 1).date() + pd.DateOffset(months=-2)).date()	# get previous 2 months invoices only
	df = XeroRequestsInvoices(day=offset_date.day, month=offset_date.month, year=offset_date.year)
	df.fillna('', inplace=True)	# replace NaN / empty Xero account numbers with '' blank [ie when qty is zero, no Xero account number is populated]
	
	cols = [f.name for f in customers.models.CustomerInvoices._meta.get_fields() if f.name not in ['id']]
	data = Dataset(headers=cols)
	data.extend(df.to_records(index=False))
	resource_obj = CustomerInvoicesResource()
	result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

	errors = [result.has_validation_errors(), result.has_errors()]
	if any(errors):
		print("Error", result.invalid_rows)

	else:
		result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
		print("Success", result.totals)

		fields = ['icp_identifier__poc__rgst_poc','icp_identifier__price_category_code__network','invoice_date__year','invoice_date__month',]
		qs = customers.models.CustomerInvoices.objects.filter(
			# consumption_period=str(billing_month).zfill(2) + '/' + str(billing_year),
			invoice_date__month = int(billing_month),	# AV-120 should be based on invoice date, not consumption period
			invoice_date__year = int(billing_year),
			item_code__uom = 'KWH'
			)
	
		# billing for load/exit only (generation 'gifted')
		qs = qs.values(*fields)       # note * unpacks arguements from list, ** unpacks a dict
		qs = qs.annotate(total=Sum('quantity'))
		df = pd.DataFrame(list(qs), dtype=str)
		if len(df) > 0:
			df['total'] = pd.to_numeric(df['total'])		# Set consumption values to numeric
			df['period'] = df.apply(lambda x: str(x['invoice_date__month']).zfill(2) + '/' + str(x['invoice_date__year']), axis=1)		# Format invoice_date field as string MM/YYYY

			df.insert(3, 'trader', trader)
			order = ['icp_identifier__poc__rgst_poc','icp_identifier__price_category_code__network','period','trader','total']
			df = df[order]
			
			df = df.set_index(list(df.iloc[:,:3].columns))
		else:
			df = pd.DataFrame(columns=[f.name for f in Billed._meta.get_fields() if f.name not in ['id']])
			
	return df


def s_hhraggr(billing_month, billing_year):

	fields = ['icp_identifier__icp_identifier',
		'icp_identifier__poc__rgst_poc',
		'icp_identifier__price_category_code__network',
		'energy_flow_direction',
	]

	qs = customers.models.HalfHourReads.objects.filter(from_datetime__year=billing_year, from_datetime__month=billing_month)
	qs = qs.values(*fields)       # note * unpacks arguements from list, ** unpacks a dict
	qs = qs.annotate(total=Sum('consumption_value'))
	df = pd.DataFrame(list(qs), dtype=str)
	
	if len(df) > 0:
		df.iloc[:,-1] = pd.to_numeric(df.iloc[:,-1])

		df.insert(0, 'trader', trader)
		df.insert(1, 'consumption_period', str(billing_month).zfill(2) + '/' + str(billing_year))
		
		df = df.set_index(list(df.iloc[:,:5].columns))
	else:
		df = pd.DataFrame(columns=[f.name for f in HHRAggr._meta.get_fields()][1:])

	return df