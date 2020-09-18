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

import utils.credentials

# SET UP CREDENTIALS FOR S3 AND SFTP SERVER
s3 = utils.credentials.boto3.client('s3') # .aws/credentials and .aws/config sets default access and server location respectively
cnopts = utils.credentials.pysftp.CnOpts(utils.credentials.known_hosts)

# DEFINED FUNCTIONS
# def get_r_portable(sftp, remotedir, bucket, key):
#     ls = []
#     for entry in sftp.listdir_attr(remotedir):
#         remotepath = remotedir + "/" + entry.filename
#         mode = entry.st_mode
#         timestamp = datetime.datetime.fromtimestamp(entry.st_mtime).strftime('%Y-%m-%dT%H:%M:%S%z')
#         if S_ISDIR(mode):
#             get_r_portable(sftp, remotepath, bucket, key)
#         elif S_ISREG(mode):
#             # Store file to memory and upload to S3 bucket
#             flo = BytesIO()
#             sftp.getfo(remotepath, flo)
#             # All files are zipped by default with only one file
#             if zipfile.is_zipfile(flo):
#                 z = zipfile.ZipFile(flo)
#                 for file in z.namelist():
#                     filename = z.getinfo(file).filename
#                     ls.append([timestamp,filename])
#                     flo.seek(0)
#                     s3.upload_fileobj(z.open(file), bucket, key + filename)
#                 # Delete file on SFTP server when uploaded to S3 bucket
#                 filename = os.path.basename(remotepath)
#                 sftp.remove(remotepath)
#                 print(filename + " has been removed from the server")
#             else:
#                 filename = os.path.basename(remotepath)
#                 ls.append([timestamp,filename])
#                 flo.seek(0)
#                 utils.credentials.s3.upload_fileobj(flo, bucket, key + filename)
#                 # Delete file on SFTP server when uploaded to S3 bucket
#                 sftp.remove(remotepath)
#                 print(filename + " has been removed from the server")
#     return ls

# def dfinjest(df, table_name, user, password):
#     # Connect to 'nzelectricity' database on AWS using login details
#     try:
#         # Connect to 'nzelectricity' database on AWS using login details
#         conn = utils.credentials.psycopg2.connect(dbname=utils.credentials.psql_db_name,
#                                     user=utils.credentials.psql_user,
#                                     password=utils.credentials.psql_pw,
#                                     host=utils.credentials.psql_host,
#                                     port=utils.credentials.psql_port)
#         cursor = conn.cursor()

#         # Print the PostgreSQL Connection properties
#         print ( conn.get_dsn_parameters(),"\n")
#         # Print the PostgreSQL version
#         cursor.execute("SELECT version();")
#         record = cursor.fetchone()
#         print("You are connected to - ", record,"\n")

#         # load the data to the connected database
#         output = StringIO()
#         df.to_csv(output, sep=',', header=False, index=False)
#         output.seek(0)
#         cursor.copy_from(output, table_name, sep=',', null='')

#         conn.commit()

#         print("Data upload was successful")

#     except (Exception, utils.credentials.psycopg2.Error) as error:
#         print("Error uploading data to PostgreSQL table", error)

#     finally:
#         # Closing database connection
#         if(conn):
#             cursor.close()
#             conn.close()
#             print("PostgreSQL connection is closed")

def add_header(trader, process_identifier, data, ref, recipient='RGST'):
    if isinstance(data, pd.DataFrame):
        data = data.values.tolist()
    ts = datetime.datetime.now()
    hdr = ['HDR', process_identifier, utils.credentials.trader, recipient, ts.strftime("%d/%m/%Y"),
            ts.strftime('%H:%M:%S'), len(data), ref]
    data.insert(0, hdr)
    return data, ts

def upload(data, s_filename, sftp_dir='toreg'):
    output = StringIO()
    writer = csv.writer(output, delimiter=',')
    writer.writerows(data)
    flo = BytesIO(output.getvalue().encode())
    flo.seek(0)
    # upload request object from s3 bucket to sftp server
    with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
        password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, sftp_dir + '/' + s_filename)


# def retrievefiles():
#     with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
#     password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
#         ls_eiepin = get_r_portable(sftp, '/EIEPin', utils.credentials.bucket, 'registry/EIEPin/')
#         ls_fromreg = get_r_portable(sftp, '/fromreg', utils.credentials.bucket, 'registry/fromreg/')
#         ls_reject = get_r_portable(sftp, '/reject', utils.credentials.bucket, 'registry/reject/')
#         ls_processed = get_r_portable(sftp, '/processed', utils.credentials.bucket, 'registry/processed/')
#         files = len(ls_eiepin) + len(ls_fromreg) + len(ls_reject) + len(ls_processed)
#         print(str(files) + ' files have been added')
#     return ls_eiepin, ls_fromreg, ls_reject, ls_processed

# def retrieve(r_filename):
#     try:
#         # listen to sftp server for r_filename
#         with utils.credentials.pysftp.Connection(
#             utils.credentials.host, username=utils.credentials.user, password=utils.credentials.pw, 
#             port=utils.credentials.port, cnopts = cnopts) as sftp:
#             # if file exists download resulting report from sftp, save to s3 bucket, remove from registry
#             file_exists = sftp.exists('/fromreg/' + r_filename)
#             wait_until = datetime.datetime.now() + timedelta(seconds=20)
#             while not file_exists and wait_until > datetime.datetime.now():
#                 time.sleep(1)
#                 file_exists = sftp.exists('/fromreg/' + r_filename)
#                 if file_exists==True: print(r_filename + ' found on server')
#         ls_eiepin, ls_fromreg, ls_reject, ls_processed = retrievefiles()
#     except Exception as e:
#         print('Error retrieving file', e)
#     return ls_eiepin, ls_fromreg, ls_reject, ls_processed

# REGISTRY METHODS
# [RQICPLIST] PR-010 request for ICP list
def rq_icplist_send(df, user_reference, address='Y'):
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
    with utils.credentials.pysftp.Connection(utils.credentials.host, username=utils.credentials.user, 
        password=utils.credentials.pw, port=utils.credentials.port, cnopts = cnopts) as sftp:
        sftp.putfo(flo, 'toreg/' + s_filename)
    return s_filename, r_filename

def process_icplist(r_filename):
    csv_obj = s3.get_object(Bucket=utils.credentials.bucket, Key='registry/fromreg/' + r_filename)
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

def s_switchnt(df, trader=utils.credentials.trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    df.iloc[:,11] = pd.to_datetime(df.iloc[:,11])
    df.iloc[:,11] = df.iloc[:,11].apply(lambda x: x.strftime("%d/%m/%Y"))
    return df


def s_switchan(df, trader=utils.credentials.trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    df.iloc[:,4] = pd.to_datetime(df.iloc[:,4])
    df.iloc[:,4] = df.iloc[:,4].apply(lambda x: x.strftime("%d/%m/%Y"))
    return df

def s_switchnw(df, trader=utils.credentials.trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    return df

def s_switchaw(df, trader=utils.credentials.trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    return df

def s_switchac(df, trader=utils.credentials.trader):
    # compile the data
    df.insert(0, 'record_type', 'P')
    df.insert(2, 'trader', trader)
    df.iloc[:,3] = pd.to_datetime(df.iloc[:,3])
    df.iloc[:,3] = df.iloc[:,3].apply(lambda x: x.strftime("%d/%m/%Y"))
    return df

def s_switchcs(df, trader=utils.credentials.trader):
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


def s_switchrr(df, trader=utils.credentials.trader):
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