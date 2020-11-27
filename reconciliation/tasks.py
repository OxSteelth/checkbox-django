from mysite.celery import app
from reconciliation.models import *

import pandas as pd

from django.db import connection
from utils.reconciliation import *
from utils.credentials import *

# GET MEP EVENT FILES
@app.task
def from_rm():

	ls, result = alt_sftp_get(host=host_rm, user=user_rm, password=pw_rm)

	files = len(ls)
	print(ls, result)
	print(str(files) + ' file(s) added')

	return result