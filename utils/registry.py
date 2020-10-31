import pandas as pd
import datetime
from datetime import timedelta
import time

import zipfile as zipfile
import csv

import os
from io import BytesIO
from io import StringIO
from stat import S_ISDIR, S_ISREG

from utils.credentials import *

# RGST: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
host = 'ftp-x.ihub-services.net'
user = 'thethreetasters_u'
pw = 'gQdHxNvs5EFM5n5ndmlZ'
port = 6022

known_hosts = hostkey(host=host,user=user,pw=pw,port=port,known_hosts=known_hosts_file)
cnopts = pysftp.CnOpts(known_hosts)

s3 = boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
s3_resource = boto3.resource('s3')

# Scripts
def add_header(trader, process_identifier, data, ref, recipient='RGST'):
    if isinstance(data, pd.DataFrame):
        data = data.values.tolist()
    ts = datetime.datetime.now()
    hdr = ['HDR', process_identifier, trader, recipient, ts.strftime("%d/%m/%Y"),
            ts.strftime('%H:%M:%S'), len(data), ref]
    data.insert(0, hdr)
    return data, ts

def upload(data, s_filename, host, user, pw, port, sftp_dir='toreg'):
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    # upload request object from s3 bucket to sftp server
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, sftp_dir + '/' + s_filename)

# REGISTRY METHODS
# [RQICPLIST] PR-010 request for ICP list
def rq_icplist_send(df, user_reference, host, user, pw, port, address='Y'):
    # compile the data
    mylist = df['icp_identifier'].tolist()
    mylist = list(dict.fromkeys(mylist))
    data = [["PRAM01","P"],["PRAM02", address]]
    mydata = [['DET', x] for x in mylist]
    data.extend(mydata)
    # add standard registry header
    data, ts = add_header(data, 'RQICPLIST', user_reference)
    # set filenames for sending to and recieving from the registry
    s_filename = 'REQ' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
    r_filename = s_filename.replace('REQ', 'LIS')
    # save request to s3 bucket for logging
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, 'toreg/' + s_filename)
    return s_filename, r_filename

def process_icplist(r_filename):
    csv_obj = s3.get_object(Bucket=bucket, Key='registry/fromreg/' + r_filename)
    body = csv_obj['Body']
    csv_string = body.read().decode('utf-8')
    # header
    header = pd.read_csv(StringIO(csv_string), nrows=0, header=0, engine='python')
    row = pd.Series(header.columns)
    header = pd.DataFrame()
    header = header.append(row, ignore_index=True)
    print(header)
    # row data
    df = pd.read_csv(StringIO(csv_string), skiprows=1, header=None, engine='python')
    return df

# SWITCHING TASKS

def s_switchnt(df, trader=trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    df.iloc[:,11] = pd.to_datetime(df.iloc[:,11])
    df.iloc[:,11] = df.iloc[:,11].apply(lambda x: x.strftime("%d/%m/%Y"))
    return df


def s_switchan(df, trader=trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    df.iloc[:,4] = pd.to_datetime(df.iloc[:,4])
    df.iloc[:,4] = df.iloc[:,4].apply(lambda x: x.strftime("%d/%m/%Y"))
    return df

def s_switchnw(df, trader=trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    return df

def s_switchaw(df, trader=trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    return df

def s_switchac(df, trader=trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    df.iloc[:,3] = pd.to_datetime(df.iloc[:,3])
    df.iloc[:,3] = df.iloc[:,3].apply(lambda x: x.strftime("%d/%m/%Y"))
    return df

def s_switchcs(df, trader=trader):
    # compile the data
    data = []

    df_1 = df.iloc[:,:3].drop_duplicates()
    df_1.insert(0, 'record_type', 'P')
    df_1.insert(2, 'trader', trader)
    df_1.iloc[:,3] = pd.to_datetime(df_1.iloc[:,3])
    df_1.iloc[:,3] = df_1.iloc[:,3].apply(lambda x: x.strftime("%d/%m/%Y"))

    for idx, value in enumerate(df_1.iloc[:,1]):                # level 1: premises
        tmp = df_1.iloc[idx,:].values.tolist()
        if len(df_1) > 0: data.append(tmp)

        df_2 = df[df.iloc[:,0]==value].iloc[:,3:6].drop_duplicates()
        df_2.insert(0, 'record_type', 'I')
        df_2.insert(1, 'icp_identifier', value)

        for idx_2, value_2 in enumerate(df_2.iloc[:,2]):        # level 2: installations
            tmp = df_2.iloc[idx_2,:].values.tolist()
            if len(df_2) > 0: data.append(tmp)

            df_3 = df[(df.iloc[:,0]==value) & (df.iloc[:,3]==value_2)].iloc[:,6:10].drop_duplicates()
            df_3.insert(0, 'record_type', 'M')
            df_3.insert(1, 'icp_identifier', value)
            df_3.iloc[:,4] = pd.to_datetime(df_3.iloc[:,4])
            df_3.iloc[:,4] = df_3.iloc[:,4].apply(lambda x: x.strftime("%d/%m/%Y"))

            for idx_3, value_3 in enumerate(df_3.iloc[:,3]):    # level 3: meters
                tmp = df_3.iloc[idx_3,:].values.tolist()
                if len(df_3) > 0: data.append(tmp)

                df_4 = df[(df.iloc[:,0]==value) & (df.iloc[:,3]==value_2) & (df.iloc[:,7]==value_3)].iloc[:,10:].drop_duplicates()
                df_4.insert(0, 'record_type', 'R')
                df_4.insert(1, 'icp_identifier', value)

                for idx_4, value_4 in enumerate(df_4.iloc[:,4]):    # level 4: registers
                    tmp = df_4.iloc[idx_4,:].values.tolist()
                    if len(df_4) > 0: data.append(tmp)
                    print('Meter Install:' + df_2.iloc[idx_2, 2] + ', Meter Component:' + df_2.iloc[idx_2, 3] + ', Register:' + value_4)

    return data


def s_switchrr(df, trader=trader):
    # compile the data
    data = []

    df_1 = df.iloc[:,:3].drop_duplicates()
    df_1.insert(0, 'record_type', 'P')
    df_1.insert(2, 'trader', trader)
    df_1.iloc[:,3] = pd.to_datetime(df_1.iloc[:,3])
    df_1.iloc[:,3] = df_1.iloc[:,3].apply(lambda x: x.strftime("%d/%m/%Y"))

    for idx, value in enumerate(df_1.iloc[:,1]):                # level 1: premises
        tmp = df_1.iloc[idx,:].values.tolist()
        if len(df_1) > 0: data.append(tmp)

        df_2 = df[(df.iloc[:,0]==value)].iloc[:,3:].drop_duplicates()
        df_2.insert(0, 'record_type', 'R')
        df_2.insert(1, 'icp_identifier', value)

        for idx_2, value_2 in enumerate(df_2.iloc[:,4]):    # level 4: registers
            tmp = df_2.iloc[idx_2,:].values.tolist()
            if len(df_2) > 0: data.append(tmp)
            print('Meter Install:' + df_2.iloc[idx_2, 2] + ', Meter Component:' + df_2.iloc[idx_2, 3] + ', Register:' + value_2)

    return data