import json
import pandas as pd
import requests
import webbrowser
import base64
import boto3
from utils.credentials import *
from io import BytesIO, StringIO

client_id = 'B203D8CB8E2C4CB8AF8C7D52ACF893F1'
client_secret = 'N5UIyJ6NpQnHUgmJhcfcQljOw5F_54W02UcW1AN109R1K7Nw'
redirect_url = 'https://www.xero.com/nz/'
scope = 'offline_access accounting.transactions accounting.contacts'
b64_id_secret = base64.b64encode(bytes(client_id + ':' + client_secret, 'utf-8')).decode('utf-8')
s3 = boto3.client('s3')

def XeroFirstAuth():
    # 1. Send a user to authorize your app
    auth_url = ('''https://login.xero.com/identity/connect/authorize?''' +
                '''response_type=code''' +
                '''&client_id=''' + client_id +
                '''&redirect_uri=''' + redirect_url +
                '''&scope=''' + scope +
                '''&state=123''')
    webbrowser.open_new(auth_url)
    
    # 2. Users are redirected back to you with a code
    auth_res_url = input('What is the response URL? ')
    start_number = auth_res_url.find('code=') + len('code=')
    end_number = auth_res_url.find('&scope')
    auth_code = auth_res_url[start_number:end_number]
    print(auth_code)
    print('\n')
    
    # 3. Exchange the code
    exchange_code_url = 'https://identity.xero.com/connect/token'
    response = requests.post(exchange_code_url, 
                            headers = {
                                'Authorization': 'Basic ' + b64_id_secret
                            },
                            data = {
                                'grant_type': 'authorization_code',
                                'code': auth_code,
                                'redirect_uri': redirect_url
                            })
    json_response = response.json()
    print(json_response)
    print('\n')
    
    # 4. Receive your tokens
    return [json_response['access_token'], json_response['refresh_token']]


# 5. Check the full set of tenants you've been authorized to access
def XeroTenants(access_token):
    connections_url = 'https://api.xero.com/connections'
    response = requests.get(connections_url,
                           headers = {
                               'Authorization': 'Bearer ' + access_token,
                               'Content-Type': 'application/json'
                           })
    json_response = response.json()
    print(json_response)
    
    for tenants in json_response:
        json_dict = tenants
    return json_dict['tenantId']


# 6.1 Refreshing access tokens
def XeroRefreshToken(refresh_token):
    token_refresh_url = 'https://identity.xero.com/connect/token'
    response = requests.post(token_refresh_url,
                            headers = {
                                'Authorization' : 'Basic ' + b64_id_secret,
                                'Content-Type': 'application/x-www-form-urlencoded'
                            },
                            data = {
                                'grant_type' : 'refresh_token',
                                'refresh_token' : refresh_token
                            })
    json_response = response.json()
    print(json_response)
    
    new_refresh_token = json_response['refresh_token']

    flo = StringIO()
    flo.write(new_refresh_token)
    flo = BytesIO(flo.getvalue().encode())
    s3.upload_fileobj(flo, bucket, 'admin' + '/' + 'refresh_token.txt')

    return [json_response['access_token'], json_response['refresh_token']]


# 6.2 Call the API
def XeroRequestsInvoices():
    obj = s3.get_object(Bucket=bucket, Key='admin' + '/' + 'refresh_token.txt')
    old_refresh_token = obj['Body'].read().decode('utf-8')
    new_tokens = XeroRefreshToken(old_refresh_token)
    xero_tenant_id = XeroTenants(new_tokens[0])
    
    get_url = 'https://api.xero.com/api.xro/2.0/Invoices' + '?' + 'Statuses=DRAFT,SUBMITTED,AUTHORISED' + 'where=Type=="ACCREC"' + '&unitdp=4'
    response = requests.get(get_url,
                           headers = {
                               'Authorization': 'Bearer ' + new_tokens[0],
                               'Xero-tenant-id': xero_tenant_id,
                               'Accept': 'application/json'
                           })
    json_response = response.json()
    df = pd.json_normalize(json_response['Invoices'], record_path=['LineItems'], meta=['InvoiceNumber','DateString','Reference'])
    # Group sum by ICP number (Reference), all VARI charges
    df.drop(['TaxType', 'Tracking', 'LineItemID'], axis=1, inplace=True)
    df['DateString'] = pd.to_datetime(df['DateString'])
    df['DateString'] = df['DateString'].dt.date
    df.columns = ['item_code','customer_category','unit_amount','tax_amount','line_amount','account_code','quantity','invoice_number','invoice_date','icp_identifier']
    
    return df

# First time running the script
# old_tokens = XeroFirstAuth()
# XeroRefreshToken(old_tokens[1])

# Every other time
# df = XeroRequestsInvoices()