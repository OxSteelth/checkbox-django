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
from stat import S_ISDIR, S_ISREG

# RM: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
host_rm = 'sftp3.energy.nzx.com'
user_rm = 'tttlsftp'
pk_rm = os.path.join(os.path.dirname(__file__), "nzx_ec2_key")
port_rm = 22

s3 = boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
s3_resource = boto3.resource('s3')

# Task scripts
def s3_deletefile(f, from_bucket, from_key):
    # deletes files from key in s3
    s3_resource.Bucket(from_bucket).Object(from_key + '/' + f).delete()
        
def get_r_portable(ls, sftp, remotedir, key, bucket):
    # iterates through remote dir and downloads/uploads and deletes files
    for entry in sftp.listdir_attr(remotedir):
        remotepath = remotedir + "/" + entry.filename
        mode = entry.st_mode
        timestamp = datetime.datetime.fromtimestamp(entry.st_mtime).strftime('%Y-%m-%dT%H:%M:%S%z')
        if S_ISDIR(mode):
            get_r_portable(ls, sftp, remotepath, key, bucket)
        elif S_ISREG(mode):
            # Store file to memory and upload to S3 bucket
            flo = BytesIO()
            sftp.getfo(remotepath, flo)
            # All files are zipped by default with only one file
            if zipfile.is_zipfile(flo):
                z = zipfile.ZipFile(flo)
                for file in z.namelist():
                    filename = z.getinfo(file).filename
                    ls.append([timestamp,filename,remotepath])
                    flo.seek(0)
                    s3.upload_fileobj(z.open(file), bucket, key + '/'+ filename)
            elif remotepath.endswith(".gz"):
                  filename = entry.filename.strip('.gz')
                  ls.append([timestamp,filename,remotepath.strip('.gz')])
                  flo.seek(0)
                  s3.upload_fileobj(flo, bucket, remotepath)
                  compressed_file = BytesIO(s3.get_object(Bucket=bucket, Key = remotepath)['Body'].read())
                  uncompressed_file = gzip.GzipFile(None, 'rb', fileobj=compressed_file)
                  s3.upload_fileobj(uncompressed_file, bucket, remotepath.strip('.gz'))
                  s3_deletefile(f=filename + '.gz', from_bucket=bucket, from_key=remotepath.strip('/' + filename + '.gz'))	# delete old .gz file
            else:
                filename = os.path.basename(remotepath)
                ls.append([timestamp,filename,remotepath])
                flo.seek(0)
                s3.upload_fileobj(flo, bucket, key + '/' + filename)
    return ls

def getfiles_rm(ls, host, user, pk, pw, port, remotepath, key, bucket=bucket):
    # iterates through remote path set by 'ls' and retrieves data
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, private_key=pk, password=pw, port=port, cnopts = cnopts) as sftp:
        ls = get_r_portable(ls, sftp, remotepath, key, bucket)
    return ls

def sftp_deletefile(file_path, host, user, pk, pw, port):
    # Delete file on SFTP server when uploaded to S3 bucket
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, private_key=pk, password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.remove(file_path)
        print(file_path + " has been removed from the server")
    # print('Override delete for testing')
    return None

def move_file(f, from_bucket, from_key, to_bucket, to_key):
    # moves files from one key to another in s3
    s3_resource.Bucket(to_bucket).Object(to_key + '/' + f).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f)
    s3_resource.Bucket(from_bucket).Object(from_key + '/' + f).delete()

    try:
        # moves the corresponding .md5 file
        # s3_resource.Bucket(to_bucket).Object(to_key + '/' + f.replace('.new','.md5')).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f.replace('.new','.md5'))
        s3_resource.Bucket(from_bucket).Object(from_key + '/' + f.replace('.new','.md5')).delete()

    except Exception as e:
        print('No .MD5 file', e)

def add_header_rm(trader, process_identifier, data, ref, recipient='NZRM'):
    if isinstance(data, pd.DataFrame):
        data = [[y for y in x if pd.notna(y)] for x in data.values.tolist()]	# ignores all None from list
        # data = data.values.tolist()
    ts = datetime.datetime.now()
    hdr = ['HDR', process_identifier, trader, recipient, ts.strftime("%d/%m/%Y"),
            ts.strftime('%H:%M:%S'), 'TPR', len(data), ref]
    data.insert(0, hdr)
    return data, ts

def upload_rm(data, s_filename, host, user, pk, pw, port, sftp_dir, save_dir):
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)

    # Archiving to s3 bucket
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    s3.upload_fileobj(flo, bucket, save_dir + '/' + s_filename)

    # Sending to sftp
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
       
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, private_key=pk, password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, sftp_dir + '/' + s_filename)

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