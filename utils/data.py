import pandas as pd
import numpy as np
import datetime

import zipfile as zipfile

import xml.etree.ElementTree as et

import os
from io import BytesIO
from io import StringIO
from stat import S_ISDIR, S_ISREG

import utils.credentials

# SET UP CREDENTIALS FOR S3 AND SFTP SERVER
s3 = utils.credentials.boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
s3_resource = utils.credentials.boto3.resource('s3')
cnopts = utils.credentials.pysftp.CnOpts(utils.credentials.known_hosts)

# RETRIEVE SFTP FILES AND UPDATE S3 ARCHIVE
def get_r_portable(ls, sftp, remotedir, key, bucket):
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

def get_data(ls, remotepath, key, bucket=utils.credentials.bucket):
    cnopts = utils.credentials.pysftp.CnOpts()    
    with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
        password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
        ls = get_r_portable(ls, sftp, remotepath, key, bucket)
    return ls

def delete_file(file_path):
    # Delete file on SFTP server when uploaded to S3 bucket
    cnopts = utils.credentials.pysftp.CnOpts()    
    with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
        password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
        sftp.remove(file_path)
        print(file_path + " has been removed from the server")

def move_file(f, from_bucket, from_key, to_bucket, to_key):
    # moves files from one key to another in s3
    s3_resource.Bucket(to_bucket).Object(to_key + '/' + f).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f)
    s3_resource.Bucket(from_bucket).Object(from_key + '/' + f).delete()

# Process data for entry for HHR
def file_hhr(file, bucket=utils.credentials.bucket, key='validate'):
    csv_obj = s3.get_object(Bucket=bucket, Key=key + '/' + file)
    body = csv_obj['Body']
    csv_string = body.read().decode('utf-8')
    # header
    header = pd.read_csv(StringIO(csv_string), nrows=0, header=0, engine='python')
    row = pd.Series(header.columns)
    header = pd.DataFrame()
    header = header.append(row, ignore_index=True)
    file_type = header.iloc[0,0]
    # row data
    df = pd.read_csv(StringIO(csv_string), skiprows=1, skipfooter=1, header=None, engine='python', parse_dates=[7,8])
    # footer (end of day line)
    df_eodl = pd.read_csv(StringIO(csv_string), skiprows=len(df)+1, header=None, engine='python', parse_dates=[8])
    return df, df_eodl, file_type

# RR data from XML files

def parse_XML(xml_file, df_cols):  
    xtree = et.parse(xml_file)
    xroot = xtree.getroot()
    # VALUE column is added to the end of the table
    df = pd.DataFrame()
    for col in df_cols:
        rows = []
        for node in xroot.iter(col):
            rows.append(node.attrib)
            if col == 'RESPONSE':
                len_response = len(rows[0])
        df = pd.concat([df, pd.DataFrame(rows)], axis=1)

    rows = []
    for node in xroot:
        for child in node.iter('READINGS'):
            for infant in child.iter('READING'):
                rows.append(infant.findtext("VALUE"))
    df = pd.concat([df, pd.DataFrame(rows, columns=["VALUE"])], axis=1)

    df.iloc[:,:len_response] = df.iloc[:,:len_response].fillna(method='ffill',axis=0)

    return df

def file_rr(file, bucket=utils.credentials.bucket, key='validate'):
    df_cols = ["RESPONSE", "ICP", "METER", "READING"]
    xml_obj = s3.get_object(Bucket=bucket, Key=key + '/' + file)
    body = xml_obj['Body']
    # parse XML file
    df = parse_XML(body, df_cols)
    # injest data
    df_output = df
    df.iloc[:,4] = pd.to_datetime(df_output.iloc[:,4])
    df.iloc[:,5] = pd.to_datetime(df_output.iloc[:,5])
    df.iloc[:,14] = pd.to_datetime(df_output.iloc[:,14])
    df.iloc[:,15] = pd.to_datetime(df_output.iloc[:,15])

    return df

