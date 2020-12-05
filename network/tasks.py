from mysite.celery import app

import pandas as pd
from .models import *
from datetime import datetime

from django.db import connection
from utils.registry import *
from utils.credentials import *

@app.task
def getEiepFiles():
    # GET REGISTRY NOTIFICATIONS    
    task_result = {}
    ls = []
    key = 'rgst/eiepin'

    try:
        host=host_rgst
        user=user_rgst
        pw=pw_rgst
        port=port_rgst

        ls = getfiles(ls=ls,host=host,user=user,pw=pw,port=port,remotepath='/EIEPin',key=key,)

        files = len(ls)
        task_result['Result'] = [str(files) + ' files have been added']
      
        for l in ls:
            ts, f, remotepath = l
            if f not in task_result:
                task_result[f] = list()
            task_result[f].append('Added to ' + key)
            # record action in notifications
            addrow = NetworkNotifications(
                            date_received=datetime.datetime.now(),
                            filepath=key,
                            filename=f)
            addrow.save()
            # remove file from SFTP path
            deletefile(remotepath, host=host, user=user, pw=pw, port=port)

    except Exception as e:
        task_result['Result'] = ['Failed to process: ' + str(e)]

    return task_result