import http.client, urllib.request, urllib.parse, urllib.error, base64
import json

PRIMARY_KEY = 'e5caed19b44744b482961f47fe0d0d12'
SECONDARY_KEY = 'fc5ebb9ae2b14c18a8af0d74db6e143f'

def getIDBySearch(streetNumber, streetName, suburbOrTown, region, PRIMARY_KEY = PRIMARY_KEY):

    headers = {
        # Request headers
        'Ocp-Apim-Subscription-Key': PRIMARY_KEY,
    }

    params = urllib.parse.urlencode({
        # Request parameters
        'streetNumber': streetNumber,
        'streetName': streetName,
        'suburbOrTown': suburbOrTown,
        'region': region,
    })

    try:
        conn = http.client.HTTPSConnection('emi.azure-api.net')
        conn.request("GET", "/ICPConnectionData/v2/search/?%s" % params, "{body}", headers)
        response = conn.getresponse()
        data = response.read()
        data = json.loads(data)
        conn.close()
    except Exception as e:
        print("[Errno {0}] {1}", e)

    return data


def getByID(id, PRIMARY_KEY = PRIMARY_KEY):

    headers = {
        # Request headers
        'Ocp-Apim-Subscription-Key': PRIMARY_KEY,
    }

    params = urllib.parse.urlencode({
    })

    try:
        conn = http.client.HTTPSConnection('emi.azure-api.net')
        conn.request("GET", "/ICPConnectionData/v2/single/?ICP=" + id + "&%s" % params, "{body}", headers)
        response = conn.getresponse()
        data = response.read()
        data = json.loads(data)
        conn.close()
    except Exception as e:
        print("[Errno {0}] {1}", e)

    return data