import requests
import base64

def GovtApiAuth(key, secret):

    b64_id_secret = base64.b64encode(bytes(key + ':' + secret, 'utf-8')).decode('utf-8')

    grant_type = 'client_credentials'
    validity_period = 7200

    data_payload = {'Data': 'data'}

    url = 'https://api.business.govt.nz/services/token'
    response = requests.post(url,
                            headers = {
                                'Authorization': 'Bearer ' + b64_id_secret,
                                'Content-Type': 'application/x-www-form-urlencoded'
                            },
                            data = {
                                'grant_type' : grant_type,
                                'validity_period': validity_period
                            })
                            
    json_response = response.json()
    print(json_response)

    return json_response['access_token']

def GovtRequestNZBN(nzbn, sandbox=True):

    if sandbox:
        # Sandbox
        key = 'TUCmUxRZnORCHokdTaYgG_xPJRoa'
        secret = 'l_dGwTzy2W3oUYfH6IZ4TFRvEyIa'
        base_url = 'https://sandbox.api.business.govt.nz/services/v4/nzbn'
    else:
        # Production
        key = 'uG17Jrq14nPkGzWAWyNfDNl8Kfca'
        secret = 'hQWv6YKyBGuoGhHuNFjht0tazYsa'
        base_url = 'https://api.business.govt.nz/services/v4/nzbn'

    get_url =  base_url + '/entities/' + nzbn

    new_token = GovtApiAuth(key, secret)

    # PROD URL endpoint: https://api.business.govt.nz/services/v4/nzbn
    response = requests.get(get_url,
                            headers = {
                                'Authorization': 'Bearer ' + new_token,
                                'Accept': 'application/json'
                            })
    
    json_response = response.json()
    print(json_response)
    

    nzbn = json_response['industryClassifications'][0]['classificationCode']
    
    return json_response, nzbn
