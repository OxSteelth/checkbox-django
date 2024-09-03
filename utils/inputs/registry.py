import pandas as pd
from datetime import timedelta, datetime
import time

import zipfile as zipfile
import csv

import os
from io import BytesIO
from io import StringIO
from stat import S_ISDIR, S_ISREG

from utils.inputs.credentials import *

# RGST: SET UP CREDENTIALS FOR S3 AND SFTP SERVER
host_rgst = 'sftp.uat.electricityregistry.co.nz'        # Change back in live host_rgst = 'sftp.electricityregistry.co.nz'
user_rgst = 'martttl'
pw_rgst = 'UY8!jCn#45Q@'
port_rgst = 22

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
        timestamp = datetime.fromtimestamp(entry.st_mtime).strftime('%Y-%m-%dT%H:%M:%S%z')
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

def sftp_deletefile(file_path, host, user, pw, port):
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
        # moves the corresponding .md5 file
        # s3_resource.Bucket(to_bucket).Object(to_key + '/' + f.replace('.new','.md5')).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f.replace('.new','.md5'))
        s3_resource.Bucket(from_bucket).Object(from_key + '/' + f.replace('.new','.md5')).delete()

    except Exception as e:
        print('No .MD5 file', e)

def add_header(trader, process_identifier, data, ref, recipient='RGST'):
    if isinstance(data, pd.DataFrame):
        data = data.values.tolist()
    ts = datetime.now()
    hdr = ['HDR', process_identifier, trader, recipient, ts.strftime("%d/%m/%Y"),
            ts.strftime('%H:%M:%S'), len(data), ref]
    data.insert(0, hdr)
    return data, ts

def upload(data, s_filename, host, user, pw, port, sftp_dir='toreg'):
    
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)

    # Archiving to s3 bucket
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    s3.upload_fileobj(flo, bucket, 'archive_sent' + '/' + sftp_dir + '/' + s_filename)

    # Sending to sftp
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    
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
    # Get preceding premises line(s)
    df_premises = df.drop_duplicates(subset=['icp_identifier']).iloc[:,:3]
    df_premises.insert(0, 'record_type', 'P')
    df_premises.insert(2, 'trader', trader)
    df_premises['transfer_date'] = pd.to_datetime(df_premises['transfer_date'])
    df_premises['transfer_date'] = df_premises['transfer_date'].apply(lambda x: x.strftime("%d/%m/%Y"))

    for idx, val in enumerate(df_premises['icp_identifier']):                # For each premises
        tmp = df_premises.iloc[idx,:].values.tolist()
        # Add in the preceding premises line
        if len(df_premises) > 0: data.append(tmp)
        # Append on installation 'I' line
        df_installation = df[df['icp_identifier'] == val].iloc[:,3:6].drop_duplicates()   # Gets relevant columns for Installation record
        df_installation.insert(0, 'record_type', 'I')
        df_installation.insert(1, 'icp_identifier', val)
        # For each installation
        for idx_2, val_2 in enumerate(df_installation['meter_installation_id']):
            tmp = df_installation.iloc[idx_2,:].values.tolist()
            if len(df_installation) > 0: data.append(tmp)
            # Append on component 'M' column values
            df_component = df[(df['icp_identifier'] == val) & (df['meter_installation_id'] == val_2)].iloc[:,6:10].drop_duplicates()
            df_component.insert(0, 'record_type', 'M')
            df_component.insert(1, 'icp_identifier', val)
            df_component['last_read_date'] = pd.to_datetime(df_component['last_read_date'])
            df_component['last_read_date'] = df_component['last_read_date'].apply(lambda x: x.strftime("%d/%m/%Y"))
            # For each register/channel
            for idx_3, val_3 in enumerate(df_component['meter_serial_id']):
                tmp = df_component.iloc[idx_3,:].values.tolist()
                if len(df_component) > 0: data.append(tmp)
                # Append on channel 'R' column values
                df_channel = df[(df['icp_identifier'] == val) & (df['meter_installation_id'] == val_2) & (df['meter_serial_id'] == val_3)].iloc[:,10:].drop_duplicates()
                df_channel.insert(0, 'record_type', 'R')
                df_channel.insert(1, 'icp_identifier', val)
                # For each register/channel
                for idx_4, val_4 in enumerate(df_channel['channel_number']):
                    tmp = df_channel.iloc[idx_4,:].values.tolist()
                    if len(df_channel) > 0: data.append(tmp)

    return data


def s_switchrr(df, trader=trader):
    # compile the data
    data = []
    # Set up premises line
    df_premises = df.drop_duplicates(subset=['icp_identifier']).iloc[:,:3]
    df_premises.insert(0, 'record_type', 'P')
    df_premises.insert(2, 'trader', trader)
    df_premises.iloc[:,3] = pd.to_datetime(df_premises.iloc[:,3])
    df_premises.iloc[:,3] = df_premises.iloc[:,3].apply(lambda x: x.strftime("%d/%m/%Y"))

    for idx, value in enumerate(df_premises['icp_identifier']):                # For each premises
        tmp = df_premises.iloc[idx,:].values.tolist()
        # Add in the preceding premises line
        if len(df_premises) > 0: data.append(tmp)
        # Append on register/channel values
        df_channels = df[(df['icp_identifier'] == value)].iloc[:,3:].drop_duplicates()  # Get only meter installation id onwards
        df_channels.insert(0, 'record_type', 'R')
        df_channels.insert(1, 'icp_identifier', value)

        # For each register/channel, only from xx onwards
        for idx, val in enumerate(df_channels['channel_number']):
            tmp = df_channels.iloc[idx,:].values.tolist()
            if len(df_channels) > 0: data.append(tmp)
            # print({'I': df_channels.iloc[idx, 2],'M':df_channels.iloc[idx, 3],'R': val})

    return data