from mysite.celery import app
from reconciliation.models import *
from reconciliation.resource import *
from django.conf import settings

import pandas as pd
from tablib import Dataset
from django.db import connection
from utils.inputs.reconciliation import *
from utils.inputs.credentials import *

import datetime
import pytz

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