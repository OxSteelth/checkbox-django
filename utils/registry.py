import pandas as pd
import datetime
from datetime import timedelta, datetime
import time

import zipfile as zipfile
import csv

import os
from io import BytesIO
from io import StringIO
from stat import S_ISDIR, S_ISREG

from utils.credentials import *

# RGST: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
host_rgst = 'ftp-x.ihub-services.net'
user_rgst = 'thethreetasters_u'
pw_rgst = 'gQdHxNvs5EFM5n5ndmlZ'
port_rgst = 6022

# known_hosts_rgst = hostkey(host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst)
cnopts = pysftp.CnOpts(knownhosts=known_hosts)

s3 = boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
s3_resource = boto3.resource('s3')

# Task scripts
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
            else:
                filename = os.path.basename(remotepath)
                ls.append([timestamp,filename,remotepath])
                flo.seek(0)
                s3.upload_fileobj(flo, bucket, key + '/' + filename)
    return ls

def getfiles(ls, host, user, pw, port, remotepath, key, bucket=bucket):
    # iterates through remote path set by 'ls' and retrieves data
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        ls = get_r_portable(ls, sftp, remotepath, key, bucket)
    return ls

def deletefile(file_path, host, user, pw, port):
    # Delete file on SFTP server when uploaded to S3 bucket
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.remove(file_path)
        print(file_path + " has been removed from the server")
    # print('Override delete for testing')
    return None

def move_file(f, from_bucket, from_key, to_bucket, to_key):
    # moves files from one key to another in s3
    s3_resource.Bucket(to_bucket).Object(to_key + '/' + f).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f)
    s3_resource.Bucket(from_bucket).Object(from_key + '/' + f).delete()

    try:
        s3_resource.Bucket(to_bucket).Object(to_key + '/' + f.replace('.new','.md5')).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f.replace('.new','.md5'))
        s3_resource.Bucket(from_bucket).Object(from_key + '/' + f.replace('.new','.md5')).delete()

    except Exception as e:
        print('No .MD5 file', e)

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
    cnopts = pysftp.CnOpts(knownhosts=known_hosts)
    with pysftp.Connection(host, username=user, 
        password=pw, port=port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, sftp_dir + '/' + s_filename)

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