from mysite.celery import app

import pandas as pd
from .models import *

from django.db import connection
from utils.registry import *
from utils.credentials import *

@app.task
def getregistryfiles():
    # GET REGISTRY NOTIFICATIONS    
    taskresult = {}
    ls = []
    key = 'fromreg'

    try:
        host=host_reg
        user=user_reg
        pw=pw_reg
        port=port_reg

        ls = getfiles(
            ls=ls,
            host=host,user=user,pw=pw,port=port,
            remotepath='/fromreg', key=key,
            known_hosts=known_hosts_reg
            )

        files = len(ls)
        taskresult['Result'] = [str(files) + ' files have been added']
        
        for i in ls:
            for ts, file, remotepath in i:
                
                deletefile(remotepath,host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_reg)

    except Exception as e:
        taskresult['Result'] = ['Failed to process' + str(e)]

    return taskresult


@app.task
def switchnotify(from_key='fromreg', to_key='switchreceived'):
    # GET REGISTRY NOTIFICATIONS    
    taskresult = {}
    
    result = s3.list_objects_v2(Bucket=bucket, Prefix=from_key)

    filenames = []
    if 'Contents' in result:
        for item in result['Contents']:
            files = item['Key'].split(from_key + "/")[1]     # uses '/' as separator for items in list
            if files!='' : filenames.append(files)
    else:
        taskresult['Result'] = ['No files found']

    if filenames!=[]:

        for f in filenames:

            switchcodes = ['NT','AN','CS','RR','NW','AW','AC']
            if f[:2] in switchcodes:
                             
                csv_obj = s3.get_object(Bucket=bucket, Key='fromreg' + '/' + f)
                body = csv_obj['Body']
                csv_string = body.read().decode('utf-8')
                # header
                header = pd.read_csv(StringIO(csv_string), nrows=0, header=0, engine='python')
                row = pd.Series(header.columns)
                header = pd.DataFrame()
                header = header.append(row, ignore_index=True)
                # row data
                df = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, index_col=False, engine='python')
                switch_icps = df.iloc[:,1].tolist()         # second entry is the ICP identifier
                switch_icps = list(set(switch_icps))

                for i in switch_icps:
                    addrow = SwitchFiles(
                        switch_type=f[:2],
                        timestamp=datetime.datetime.strptime(f[2:10] + f[10:16], '%Y%m%d%H%M%S'),    # CCYYMMDD + HHMMSS timestamp of creation
                        filename=f,
                        icp_identifier=i)
                    addrow.save()
                    taskresult[f] = {str(f[:2]) : str(i)}

                move_file(f, from_bucket=bucket, from_key=from_key, to_bucket=bucket, to_key=to_key)


    return taskresult
