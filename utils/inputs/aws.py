import boto3
from utils.inputs.credentials import *
from datetime import datetime
from io import BytesIO
import zipfile
import requests

def download_single_from_s3(bucket_name, remote_key, expires_in=600):

    s3 = boto3.client('s3')
    url = s3.generate_presigned_url(
                                    'get_object', 
                                    Params = { 
                                                'Bucket': bucket, 
                                                'Key': remote_key, }, 
                                    ExpiresIn = expires_in, )
    return url


def download_multiple_from_s3(queryset, expires_in=600):
    # set up zip folder
    timestamp = datetime.today().strftime('%d%m%YT%H%M')
    zip_subdir = "Archived_" + timestamp
    zip_filename = zip_subdir + ".zip"
    byte_stream = BytesIO()
    zf = zipfile.ZipFile(byte_stream, "w")

    for f in queryset:
        filepath, filename =  f.filepath, f.filename
        s3_template_path = filepath + '/' + filename

        s3 = boto3.client('s3')
        url = s3.generate_presigned_url(
                                    'get_object', 
                                    Params = { 
                                                'Bucket': bucket, 
                                                'Key': s3_template_path, }, 
                                    ExpiresIn = expires_in, )

        with requests.get(url, stream=True) as file_response:

            if file_response.status_code == 200:
                # Save the file to zip file
                zf.writestr(filename, file_response.content)

    # close the zip folder and return
    zf.close()

    return zip_filename, zf, byte_stream

        

        