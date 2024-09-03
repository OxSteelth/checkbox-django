import pandas as pd
import datetime

import zipfile as zipfile
from tablib import Dataset
import xml.etree.ElementTree as et

import os
from io import BytesIO
from io import StringIO
from stat import S_ISDIR, S_ISREG
from customers.models import *
from customers.resource import *
from utils.inputs.credentials import *

# MEP_IHUB: Input SFTP access details
host_ihub = 'sftp.intellihub.com.au'
user_ihub = 'tttl_nz_prd'
pw_ihub = 'FfVz8w5wl7EyWL6ubH0t'
port_ihub = 5022

host_mtrx = 'ftp.ihub-services.net'
user_mtrx = 'thethreetasters'
pw_mtrx = 'izD1MKTHqJVde7s5vpLW'
port_mtrx = 6022

# known_hosts_ihub = hostkey(host=host_ihub,user=user_ihub,pw=pw_ihub,port=port_ihub)

# MEP_VECTOR: Input SFTP access details
host_vect = 'ftp.amsco.co.nz'
user_vect = 'TTTLsftp'
pw_vect = 'bVsX6GMmLJ7z'
port_vect = 22

# known_hosts_vect = hostkey(host=host_vect,user=user_vect,pw=pw_vect,port=port_vect)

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
            if zipfile.is_zipfile(flo) and os.path.splitext(remotepath)[1]!='.xlsx' and os.path.splitext(remotepath)[1]!='.xls':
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
        # move the corresponding .md5 file
        # s3_resource.Bucket(to_bucket).Object(to_key + '/' + f.replace('.new','.md5')).copy_from(CopySource=from_bucket + '/' + from_key + '/' + f.replace('.new','.md5'))
        s3_resource.Bucket(from_bucket).Object(from_key + '/' + f.replace('.new','.md5')).delete()

    except Exception as e:
        print('No .MD5 file', e)

def s3_deletefile(f, from_bucket, from_key):
    # deletes files from key in s3
    s3_resource.Bucket(from_bucket).Object(from_key + '/' + f).delete()

    try:
        s3_resource.Bucket(from_bucket).Object(from_key + '/' + f.replace('.new','.md5')).delete()

    except Exception as e:
        print('No .MD5 file', e)

    try:
        s3_resource.Bucket(from_bucket).Object(from_key + '/' + f + '.md5').delete()

    except Exception as e:
        print('No .MD5 file', e)

def hhrreads(data_input, filepath, filename, raise_errors=False):
    # Set headers
    cols = [f.name for f in HalfHourReads._meta.get_fields() if f.name not in ['id']]

    data = Dataset(headers=cols)

    # Prepare datasets
    data_input.insert(len(data_input.columns), 'filepath', filepath)
    data_input.insert(len(data_input.columns), 'filename', filename)

    data.extend(data_input.to_records(index=False))

    resource = HalfHourReadsResource()
    # Dry run of import and validation
    result = resource.import_data(data, dry_run=True, raise_errors=raise_errors, use_transactions=True, collect_failed_rows=True)

    # Output result from dry run
    summary_result = [result.has_validation_errors(), result.has_errors()]

    # Actual data import and report errors
    if any(summary_result):
        task_result = result.totals
    else:
        result = resource.import_data(data, dry_run=False, raise_errors=raise_errors, use_transactions=True)
        task_result = result.totals

    return task_result

def midnightreads(data_input, filepath, filename, raise_errors=False):
    # Set headers
    cols = [f.name for f in MidnightReads._meta.get_fields() if f.name not in ['id']]

    data = Dataset(headers=cols)

    # Prepare datasets
    data_input.insert(len(data_input.columns), 'filepath', filepath)
    data_input.insert(len(data_input.columns), 'filename', filename)

    data.extend(data_input.to_records(index=False))

    resource = MidnightReadsResource()
    # Dry run of import and validation
    result = resource.import_data(data, dry_run=True, raise_errors=raise_errors, use_transactions=True, collect_failed_rows=True)

    # Output result from dry run
    summary_result = [result.has_validation_errors(), result.has_errors()]

    # Actual data import and report errors
    if any(summary_result):
        task_result = result.totals
    else:
        result = resource.import_data(data, dry_run=False, raise_errors=raise_errors, use_transactions=True)
        task_result = result.totals

    return task_result


# For parsing IHUB RRs from XML files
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

def registerreads(data_input, filepath, filename, raise_errors=False):
    # Set headers
    cols = [f.name for f in RegisterReads._meta.get_fields() if f.name not in ['id']]
    data = Dataset(headers=cols)

    # Prepare datasets
    data_input.insert(len(data_input.columns), 'filepath', filepath)
    data_input.insert(len(data_input.columns), 'filename', filename)
    data.extend(data_input.to_records(index=False))
    resource = RegisterReadsResource()

    # Dry run of import
    result = resource.import_data(data, dry_run=True, raise_errors=raise_errors, use_transactions=True, collect_failed_rows=True)

    # Actual data import
    summary_result = [result.has_validation_errors(), result.has_errors()]
    if any(summary_result):
        task_result = result.totals

    else:
        result = resource.import_data(data, dry_run=False, raise_errors=raise_errors, use_transactions=True)
        task_result = result.totals


    return task_result


