from customers.resource import RsIcpListResource
from switching.resource import SwitchNotificationsResource
from customers.models import Customers, RegisterReads, RsIcpList
from mysite.celery import app
from django.conf import settings

import pytz
import pandas as pd
from .models import *
import datetime
from tablib import Dataset

from django.db import connection
from utils.inputs.registry import *
from utils.inputs.credentials import *

@app.task
def get_rgst_files():
    # GET REGISTRY NOTIFICATIONS    
    task_result = {}
    ls_1, ls_2, ls_3 = [], [], []
    s3_key = ['rgst/fromreg','rgst/processed','rgst/reject']
    key_switchfiles = 'rgst/switchfiles'

    try:
        host=host_rgst
        user=user_rgst
        pw=pw_rgst
        port=port_rgst

        ls_1 = getfiles(ls=ls_1,host=host,user=user,pw=pw,port=port,remotepath='/' + s3_key[0].split('/')[-1], key=s3_key[0],)
        ls_2 = getfiles(ls=ls_2,host=host,user=user,pw=pw,port=port,remotepath='/' + s3_key[1].split('/')[-1], key=s3_key[1],)
        ls_3 = getfiles(ls=ls_3,host=host,user=user,pw=pw,port=port,remotepath='/' + s3_key[2].split('/')[-1], key=s3_key[2],)

        task_result['fromreg'] = [str(len(ls_1)) + ' files have been added']
        task_result['processed'] = [str(len(ls_2)) + ' files have been added']
        task_result['reject'] = [str(len(ls_3)) + ' files have been added']

        ls = [ls_1, ls_2, ls_3]

        switchcodes = ['RQSWITCHNT','RQSWITCHAN','RQSWITCHCS','RQSWITCHRR','RQSWITCHNW','RQSWITCHAW','RQSWITCHAC']
        switchcodes.extend([s.replace('RQ','RS') for s in switchcodes])

        for idx, i in enumerate(ls, start=0):
            for j in i:
                ts, f, remotepath = j
                # check if file is a switch file
                csv_obj = s3.get_object(Bucket=bucket, Key=s3_key[idx] + '/' + f)
                body = csv_obj['Body']
                csv_string = body.read().decode('utf-8')
                # header
                hdr = StringIO(csv_string).read().split('\n')[0].split(',')

                if len(hdr) > 1:
                    fileType = hdr[1]
                    commentFile = fileType
                    fileCreationDate = hdr[4]		# DD/MM/YYYY
                    fileCreationTime = hdr[5]		# HH:MM:SS
                    fileCreationDateTime = datetime.strptime(str(fileCreationDate) + ' ' + str(fileCreationTime), '%d/%m/%Y %H:%M:%S')
                    timezone = pytz.timezone(settings.TIME_ZONE)
                    fileCreationDateTime = timezone.localize(fileCreationDateTime)
                    noRecords = hdr[6]
                    # userReference = hdr[7]

                    # if file is a switch receive file, move file into s3 bucket for archiving
                    if fileType in switchcodes:
                        # row data
                        addrow = RegistryNotifications(
                            date_received=fileCreationDateTime,
                            filepath=key_switchfiles,
                            filename=f,
                            comment=commentFile)
                        addrow.save()

                        if fileType == 'RSSWITCHCS':        # RS-050 file
                            # if complete switch file, must use same switch event meter reading as losing trader, or send RR file withing five business days to request change
                            body = pd.read_csv(StringIO(csv_string), names=['record','icp_identifier','installation','serial','channel','reading','type'], skiprows=1, header=None, index_col=False, engine='python')
                            # Get metering configuration and last read date(s)
                            def retro_dictify(frame):
                                d = {}
                                for row in frame.values:
                                    here = d
                                    for elem in row[:-2]:
                                        if elem not in here:
                                            here[elem] = {}
                                        here = here[elem]
                                    here[row[-2]] = row[-1]
                                return d

                            config = retro_dictify(body.loc[body['record']=='M'].iloc[:,[1,2,3,4]])

                            # Sequence of input file: ICP number, Metering Installation Identifier, Metering Component Serial Number, Channel Number
                            df = body.loc[body['record']=='R'].iloc[:,1:]     # Only look at 'R' record types of 'cumulative' type reads (i.e., Register Reads)

                            for idx_2, row in df.iterrows():

                                ts = datetime.strptime(config[row['icp_identifier']][row['installation']][row['serial']],'%d/%m/%Y')
                                ts = ts.replace(hour=0, minute=1)

                                timezone = pytz.timezone(settings.TIME_ZONE)
                                ts = timezone.localize(ts)

                                obj = RegisterReads(
                                    icp_identifier_id=str(Customers.objects.get(icp_identifier=row['icp_identifier']).id),
                                    meter_serial_number=row['serial'],
                                    timestamp=ts,
                                    stoptime=ts,
                                    uom='KWH',
                                    logical_channel=None,
                                    energy_flow_direction='X',
                                    rcc_period=None,
                                    reading_type=row['type'],
                                    register_number=row['channel'],
                                    value=row['reading'],
                                    filepath=key_switchfiles,
                                    filename=f,
                                )
                                obj.save()
                        
                        move_file(f, from_bucket=bucket, from_key=s3_key[idx], to_bucket=bucket, to_key=key_switchfiles)

                    # If file is automated monthly ICP list from Registry (PR-020)
                    elif fileType=='RSICPLIST':
                        # Prepare dataset
                        cols = [f.name for f in RsIcpList._meta.get_fields()][1:]
                        data, data_import = Dataset(headers=cols), Dataset()
                        data_import = data_import.load(csv_string.split('\n')[1:], format='csv', headers=None)
                        data.extend(data_import)
                        # Import data on dry run
                        resourceObj = RsIcpListResource()
                        importResult = resourceObj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True, collect_failed_rows=True)

                        errors = [importResult.has_validation_errors(), importResult.has_errors()]
                        if any(errors):
                            print(f, "Error", importResult.invalid_rows)
                            if f not in task_result:
                                task_result[f] = list()
                            task_result[f].append('Errors found in dry run import')
                        else:
                            # Import data for real
                            importResult = resourceObj.import_data(data, dry_run=False, use_transactions=True)
                            print(f, "Successfully uploaded")
                            if f not in task_result:
                                task_result[f] = list()
                            task_result[f].append("Successfully uploaded")
                            task_result[f].append(importResult.totals)

                    # If file is automated monthly ICP list from Registry (PR-020)
                    elif fileType=='RSSWBRCURD':
                        SwitchNotifications.objects.all().delete()      # clear all previous switching notifications
                        # Prepare dataset
                        cols = [f.name for f in SwitchNotifications._meta.get_fields()][1:]
                        data, data_import = Dataset(headers=cols), Dataset()
                        data_import = data_import.load(csv_string.split('\n')[1:], format='csv', headers=None)
                        data.extend(data_import)
                        # Import data on dry run
                        resourceObj = SwitchNotificationsResource()
                        importResult = resourceObj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True, collect_failed_rows=True)

                        errors = [importResult.has_validation_errors(), importResult.has_errors()]
                        if any(errors):
                            print(f, "Error", importResult.invalid_rows)
                            if f not in task_result:
                                task_result[f] = list()
                            task_result[f].append('Errors found in dry run import')
                        else:
                            # Import data for real
                            importResult = resourceObj.import_data(data, dry_run=False, use_transactions=True)
                            print(f, "Successfully uploaded")
                            if f not in task_result:
                                task_result[f] = list()
                            task_result[f].append("Successfully uploaded")
                            task_result[f].append(importResult.totals)

                    else:
                        addrow = RegistryNotifications(
                            date_received=fileCreationDateTime,
                            filepath=s3_key[idx],
                            filename=f,
                            comment=commentFile)
                        addrow.save()
                        
                        if f not in task_result:
                            task_result[f] = list()
                        task_result[f].append('Added to ' + s3_key[idx])

                else:
                    # Else, if no header, record uploaded file to notifications and task_result
                    timezone = pytz.timezone(settings.TIME_ZONE)
                    current_time = timezone.localize(datetime.today())
                    addrow = RegistryNotifications(
                        date_received=current_time,
                        filepath=s3_key[idx],
                        filename=f,
                        comment=None)
                    addrow.save()
                    
                    if f not in task_result:
                        task_result[f] = list()
                    task_result[f].append('Added to ' + s3_key[idx])

                # remove file from SFTP path
                sftp_deletefile(remotepath, host=host, user=user, pw=pw, port=port)

    except Exception as e:
        task_result['Result'] = ['Failed to process: ' + str(e)]
        raise

    return task_result

