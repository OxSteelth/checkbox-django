from mysite.celery import app
from reconciliation.models import *

import pandas as pd

from django.db import connection
from utils.reconciliation import *
from utils.credentials import *

# GET MEP EVENT FILES
@app.task
def getFromRM():

	key = 'reconciliation/from_rm'

	ls, timestamp, result = alt_sftp_get(host=host_rm, user=user_rm, password=pw_rm, remotepath='reconciliation/from_rm', savepath=key)

	files = len(ls)
	print(ls, result)

	# record action in notifications
	for i,f in enumerate(ls):
		# read in header
		gs_reports = ['ICPMISS', 'ICPCOMP', 'ESUPSUB', 'ACCYHHR', 'ACCYNHH']


		addrow = ReconciliationNotifications(
						date_received=timestamp[i],
						filepath=key + '/',
						filename=f)
		addrow.save()

	print(str(files) + ' file(s) added')

	return result