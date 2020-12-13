from mysite.celery import app
from reconciliation.models import *
from reconciliation.resource import *
from django.conf import settings

import pandas as pd
from tablib import Dataset
from django.db import connection
from utils.reconciliation import *
from utils.credentials import *

import datetime
import pytz

# GET MEP EVENT FILES
@app.task
def getFromRM():

	result = {}
	key = 'reconciliation/from_rm'
	# Get all files from RM
	ls, sftpResult = alt_sftp_get(host=host_rm, user=user_rm, password=pw_rm, remotepath='reconciliation/from_rm', savepath=key)
	result['sftpResults'] = [sftpResult]
	# ls_all = ['test1.err.gz', 'test2.err.gz', 'TTTL_E_NZRM_BILLED_202001_20201129_0907.err.gz', 'TTTL_E_NZRM_HHRVOLS_202001_20201127_0842.err.gz']
	# Get files already downloaded to s3
	# s3_objects = s3.list_objects_v2(Bucket=bucket, Prefix=key)
	# ls_old = []
	# if 'Contents' in s3_objects:
	# 	for item in s3_objects['Contents']:
	# 		files = item['Key'].split(key + "/")[1]     # uses '/' as separator for items in list
	# 		if files!='' : ls_old.append(files)
	# else:
	# 	result['ExistingFiles'] = ['No files found in S3 bucket']

	# ls_new = [i for i in ls_all if i not in ls_old]
	# record action in notifications
	if ls!=[]:
		for i,f in enumerate(ls):
			# For key GS reports from RM
			gsReports = ['ICPMISS', 'ICPCOMP', 'ESUPSUB', 'ACCYHHR', 'ACCYNHH']
			gsModels = [ICPMiss, ICPComp, ESupSub, Accy, Accy]
			gsResource = [ICPMissResource(), ICPCompResource(), ESupSubResource(), AccyResource(), AccyResource]
			# Get content from file
			csv_obj = s3.get_object(Bucket=bucket, Key=key + '/' + f)
			body = csv_obj['Body']
			csv_string = body.read().decode('utf-8')
			# File description
			hdr = pd.read_csv(StringIO(csv_string), nrows=1, header=0, engine='python')
			row = pd.Series(hdr.columns)
			hdr = pd.DataFrame()
			hdr = hdr.append(row, ignore_index=True)
			# Key values found in header
			fileType = hdr.iloc[0,1]
			if fileType=='RMERR' or f.endswith(".err"):
				fileCreationDateTime = datetime.datetime.strptime(hdr.iloc[0,6], '%d/%m/%Y %H:%M:%S')
				with open(StringIO(csv_string), 'r') as file:
					data = file.read()
					body = data.split('\n')[1]
				fileComment = body
			else:
				fileCreationDate = hdr.iloc[0,4]		# DD/MM/YYYY
				fileCreationTime = hdr.iloc[0,5]		# HH:MM:SS

				fileCreationDateTime = datetime.datetime.strptime(str(fileCreationDate) + ' ' + str(fileCreationTime), '%d/%m/%Y %H:%M:%S')
				timezone = pytz.timezone(settings.TIME_ZONE)
				fileCreationDateTime = timezone.localize(fileCreationDateTime)

				noRecords = hdr.iloc[0,7]
				fileComment = fileType
			
			# If file is in list of types of GS reports
			if fileType in gsReports:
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
					print("Error", importResult.invalid_rows)
					result[f] = ['Errors found in dry import']
				else:
					# Import data for real
					importResult = resourceObj.import_data(data, dry_run=False, use_transactions=True)
					result[f] = ["Successfully uploaded"]

			elif fileType not in gsReports:
				addrow = ReconciliationNotifications(
								date_received=fileCreationDateTime,
								filepath=key + '/',
								filename=f,
								comment=fileComment)
				addrow.save()
		
		files = len(ls)
		result['TaskResult'] = [str(files) + ' file(s) added']

	return result