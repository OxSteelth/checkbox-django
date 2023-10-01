import json
import pandas as pd
import requests
import webbrowser
import base64
import boto3
from utils.inputs.credentials import *
from io import BytesIO, StringIO
from django.db.models import Case, When, Q
from django.db.models.functions import Concat
from django.db.models import Value

from customers.models import *

client_id = 'B203D8CB8E2C4CB8AF8C7D52ACF893F1'
client_secret = 'N5UIyJ6NpQnHUgmJhcfcQljOw5F_54W02UcW1AN109R1K7Nw'
redirect_url = 'https://www.xero.com/nz/'
scope = 'offline_access accounting.transactions accounting.settings accounting.contacts'
b64_id_secret = base64.b64encode(bytes(client_id + ':' + client_secret, 'utf-8')).decode('utf-8')
s3 = boto3.client('s3')

# First time running the script, run:
# old_tokens = XeroFirstAuth()
# XeroRefreshToken(old_tokens[1])

# Every other time, run:
# df = XeroRequestsInvoices()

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
def XeroRequestsInvoices(day,month,year):
    # Important Note: This API only returns up to 100 invoices in a single API call. Any further invoices require pagination with query paramter '&page=1' 
    obj = s3.get_object(Bucket=bucket, Key='admin' + '/' + 'refresh_token.txt')
    old_refresh_token = obj['Body'].read().decode('utf-8')
    new_tokens = XeroRefreshToken(old_refresh_token)
    xero_tenant_id = XeroTenants(new_tokens[0])

    get_url = 'https://api.xero.com/api.xro/2.0/Invoices' + '?' + 'Statuses=PAID,SUBMITTED,AUTHORISED' + '&where=Type=="ACCREC"' + '+AND+Date>=DateTime(' + str(year) + ',' + str(month).zfill(2) + ',' + str(day).zfill(2) + ')' + '&unitdp=4'
    response = requests.get(get_url,
                            headers = {
                                'Authorization': 'Bearer ' + new_tokens[0],
                                'Xero-tenant-id': xero_tenant_id,
                                'Accept': 'application/json'
                            })
    json_response = response.json()
    df = pd.json_normalize(json_response['Invoices'], record_path=['LineItems'], meta=['InvoiceNumber','DateString','Reference'])
    # Group sum by ICP number (Reference), all VARI charges
    df.drop(['TaxType', 'Tracking', 'LineItemID', 'Item.ItemID', 'Item.Name', 'Item.Code','DiscountRate'], axis=1, inplace=True, errors='ignore')
    df['DateString'] = pd.to_datetime(df['DateString'])
    df['DateString'] = df['DateString'].dt.date

    reorder = ['ItemCode','Description','UnitAmount','TaxAmount','LineAmount','AccountCode','Quantity','InvoiceNumber','DateString','Reference']
    df = df[reorder]
    df.columns = ['item_code','customer_category','unit_amount','tax_amount','line_amount','account_code','quantity','invoice_number','invoice_date','icp_identifier']

    # Create dict for mapping invoice number -> consumption period
    # If consumption period exists (as Description), extrapolate start and end dates, otherwise None
    date_dict = df[df['item_code'].isna()][['invoice_number','customer_category']]
    date_dict['start_date'] = date_dict['customer_category'].apply(lambda x: x[17:28] if 'For the period' in x else None)
    date_dict['end_date'] = date_dict['customer_category'].apply(lambda x: x[32:43] if 'For the period' in x else None)
    date_dict['start_date'] = pd.to_datetime(date_dict['start_date'], format='%d %b %Y')
    date_dict['end_date'] = pd.to_datetime(date_dict['end_date'], format='%d %b %Y')
    date_dict.dropna(inplace=True)
    date_dict = date_dict[['invoice_number','start_date','end_date']]
    date_dict = date_dict.to_dict('records')

    start_dates = {i['invoice_number']:i['start_date'] for i in date_dict}
    end_dates = {i['invoice_number']:i['end_date'] for i in date_dict}

    df.dropna(inplace=True,subset=['item_code'])        # deletes all rows without an 'ItemCode'

    df['start_date'] = df.apply(lambda x: start_dates[x['invoice_number']].strftime('%Y-%m-%d') if x['invoice_number'] in start_dates else None, axis=1)
    df['end_date'] = df.apply(lambda x: end_dates[x['invoice_number']].strftime('%Y-%m-%d') if x['invoice_number'] in end_dates else None, axis=1)

    return df

def XeroRequestsCustomers():
    # Automatically creates and/or updates customers on Xero for billing
    obj = s3.get_object(Bucket=bucket, Key='admin' + '/' + 'refresh_token.txt')
    old_refresh_token = obj['Body'].read().decode('utf-8')
    new_tokens = XeroRefreshToken(old_refresh_token)
    xero_tenant_id = XeroTenants(new_tokens[0])

    fields = ['Name',
                    'AddressLine1',
                    'customer_firstname',
                    'customer_lastname',
                    'customer_no',
                    'email',
                    'billing_address_suburb',
                    'billing_address_region',
                    'billing_address_postcode',
                ]

    qs = CustomerProfile.objects.all()
    # Construct data frame
    qs = qs.annotate(
        Name=Case(
            When(Q(customer_name=None), then=Concat('customer_firstname', Value(' '), 'customer_lastname')),
            default='customer_name',
        ),
        # AddressLine1=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street'),
        AddressLine1=Case(
            When(billing_address_unit__regex=r'^[0-9]{1,2}$', then=Concat(Value('Unit '), 'billing_address_unit', Value(', '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__regex=r'^[0-9]{3,}$', then=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__regex=r'^[a-zA-Z]{1,2}$', then=Concat(Value('Unit '), 'billing_address_unit', Value(', '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__regex=r'^[a-zA-Z]{3,}$', then=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__regex=r'^[a-zA-Z]\d+', then=Concat('billing_address_unit', Value(', '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__contains=r'/', then=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__contains=r'-', then=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__contains=r' ', then=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street')),
            When(billing_address_unit__isnull=True, then=Concat('billing_address_unit', Value(' '), 'billing_address_number', Value(' '), 'billing_address_street')),
        )
        )
    qs = qs.values(*fields,)
    qs.order_by(*fields,)
    df = pd.DataFrame(list(qs))
    df.insert(4,'AddressType','POBOX')
    df.insert(5,'IsCustomer','true')
    df.columns = ['FirstName','LastName','AccountNumber','EmailAddress','AddressType','IsCustomer','AddressLine2','City','PostalCode','Name','AddressLine1']
    df['PostalCode'] = df['PostalCode'].apply(lambda x: "" if x is None else str(x))
    df['Name'] = df['Name'].apply(lambda x: x.lstrip())
    df['Name'] = df['Name'].apply(lambda x: x.rstrip())
    df['AddressLine1'] = df['AddressLine1'].apply(lambda x: x.lstrip())
    df['AddressLine1'] = df['AddressLine1'].apply(lambda x: x.rstrip())

    cols = df.columns.difference(['Name','FirstName','LastName','AccountNumber','EmailAddress','IsCustomer'])    # columns to keep as meta
    data_upload = df.groupby(['Name','FirstName','LastName','AccountNumber','EmailAddress','IsCustomer'])[cols]
    data_upload = data_upload.apply(lambda x: x.to_dict('r'))
    data_upload = data_upload.reset_index(name='Addresses')
    data_upload = data_upload.to_json(orient='records')
    data_upload = json.loads(data_upload)
    # Different json structure for Xero if more than one element
    data_upload = {"Contacts": data_upload}

    post_url = 'https://api.xero.com/api.xro/2.0/Contacts'
    response = requests.post(post_url,
                            headers = {
                                'Authorization': 'Bearer ' + new_tokens[0],
                                'Xero-tenant-id': xero_tenant_id,
                                'Accept': 'application/json'
                            },
                            json = data_upload)
                            
    json_response = response.json()

    return json_response


def XeroRequestsContactList():
    
    # upload all contacts and contact information for billing
    json_response = XeroRequestsCustomers()
    
    # get ContactIDs from Xero for mapping
    obj = s3.get_object(Bucket=bucket, Key='admin' + '/' + 'refresh_token.txt')
    old_refresh_token = obj['Body'].read().decode('utf-8')
    new_tokens = XeroRefreshToken(old_refresh_token)
    xero_tenant_id = XeroTenants(new_tokens[0])

    get_url = 'https://api.xero.com/api.xro/2.0/Contacts'
    response = requests.get(get_url,
                            headers = {
                                'Authorization': 'Bearer ' + new_tokens[0],
                                'Xero-tenant-id': xero_tenant_id,
                                'Accept': 'application/json'
                            }
                            )
                            
    json_response = response.json()

    df = pd.json_normalize(json_response['Contacts'])
    df = df[['ContactID','Name','FirstName','LastName']].dropna()
    contactlist = df.values.tolist()

    contactlist = {k[1]:k[0] for k in contactlist}
    
    return contactlist

def remove_nulls(d):
    return {k: v for k, v in d.items() if v is not None}

def XeroRequestsDraftInvoices(df):
    # Automatically creates and/or updates customers on Xero for billing
    obj = s3.get_object(Bucket=bucket, Key='admin' + '/' + 'refresh_token.txt')
    old_refresh_token = obj['Body'].read().decode('utf-8')
    new_tokens = XeroRefreshToken(old_refresh_token)
    xero_tenant_id = XeroTenants(new_tokens[0])
    # Creation of nested json file
    cols = df.columns.difference(['Type','Date','DueDate','Reference','Status','ContactID'])    # columns to keep as meta
    data_upload = df.groupby(['Type','Date','DueDate','Reference','Status','ContactID'])[cols]
    data_upload = data_upload.apply(lambda x: x.to_dict('r'))
    data_upload = data_upload.reset_index(name='LineItems')

    data_upload['ContactID'] = data_upload.ContactID.apply(lambda x: {'ContactID': x})
    data_upload.rename(columns={'ContactID':'Contact'}, inplace=True)
    data_upload['Date'] = data_upload['Date'].astype(str)
    data_upload['DueDate'] = data_upload['DueDate'].astype(str)
    data_upload = data_upload.to_json(orient='records')
    data_upload = json.loads(data_upload, object_hook=remove_nulls)     # object_hook added to remove keys with None value
    # Different json structure for Xero if more than one element
    data_upload = {"Invoices": data_upload}

    # Upload draft invoices to Xero
    post_url = 'https://api.xero.com/api.xro/2.0/Invoices?unitdp=4'
    response = requests.post(post_url,
                            headers = {
                                'Authorization': 'Bearer ' + new_tokens[0],
                                'Xero-tenant-id': xero_tenant_id,
                                'Accept': 'application/json'
                            },
                            json = data_upload)
                            
    json_response = response.json()

    return json_response

def XeroRequestsUpdateItems(ls):
    # Automatically creates and/or updates customers on Xero for billing
    obj = s3.get_object(Bucket=bucket, Key='admin' + '/' + 'refresh_token.txt')
    old_refresh_token = obj['Body'].read().decode('utf-8')
    new_tokens = XeroRefreshToken(old_refresh_token)
    xero_tenant_id = XeroTenants(new_tokens[0])
    
    # Creation of json file
    
    # qs = RetailPriceComponent.objects.all()

    # filter by list of items updated
    qs = RetailPriceComponent.objects.filter(
        item_code__in=ls,
    )

    fields = ['item_code','retail_price_category','rate']
    qs = qs.values(*fields,)
    qs.order_by(*fields,)
    df = pd.DataFrame(list(qs))
    df.columns = ['Code', 'Name', 'UnitPrice']
    df['Description'] = df['Name']                         # Sales Description that shows up on invoice
    df.insert(4, column='AccountCode', value=str(200))    # code all items to '200 - Sales to customers'
    df.insert(5, column='IsSold', value=True)
    df.insert(6, column='IsPurchased', value=False)

    # Nest the dataframe
    cols = df.columns.difference(['Code','Name','Description','IsSold','IsPurchased'])    # columns to keep as meta
    data_upload = df.groupby(['Code','Name','Description','IsSold','IsPurchased'])[cols]
    data_upload = data_upload.apply(lambda x: x.to_dict('records')[0])
    data_upload = data_upload.reset_index(name='SalesDetails')
    
    n = 100     # chunk size, Xero API Items can only upload 100 items at a time
    chunked_data = [data_upload[i:i+n] for i in range(0, data_upload.shape[0], n)]

    json_result = []

    for i in range(0, len(chunked_data)):

        data = chunked_data[i].to_json(orient='records')
        data = json.loads(data, object_hook=remove_nulls)     # object_hook added to remove keys with None value
        # Different json structure for Xero if more than one element
        data = {"Items": data}

        # Upload draft invoices to Xero
        post_url = 'https://api.xero.com/api.xro/2.0/Items?unitdp=4'
        response = requests.post(post_url,
                                headers = {
                                    'Authorization': 'Bearer ' + new_tokens[0],
                                    'Xero-tenant-id': xero_tenant_id,
                                    'Accept': 'application/json'
                                },
                                json = data)
                                
        json_response = response.json()
        print(json_response)

        if 'Status' in json_response:
            json_result.append(json_response['Status'])

        else:
            json_result.append(json_response)
    
    return json_result