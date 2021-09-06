import http.client, urllib.request, urllib.parse, urllib.error, base64
import json
from utils.models import *
from utils.inputs.choices import *
from unidecode import unidecode

PRIMARY_KEY = 'e5caed19b44744b482961f47fe0d0d12'
SECONDARY_KEY = 'fc5ebb9ae2b14c18a8af0d74db6e143f'

def getIDBySearch(streetNumber, streetName, suburbOrTown, region, PRIMARY_KEY = PRIMARY_KEY):
    headers = {
        # Request headers
        'Ocp-Apim-Subscription-Key': PRIMARY_KEY,
    }

    params = urllib.parse.urlencode({
        # Request parameters
        'streetNumber': unidecode(streetNumber),
        'streetName': unidecode(streetName),
        'suburbOrTown': unidecode(suburbOrTown),
        'region': unidecode(region),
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


def validateICPAsCustomer(id):
    # Checks ICP using Registry API whether ICP meets our requirements to be our customer
    # returns either 'CanSupply', 'CannotSupply', or 'ValidationFailed'
    data = getByID(id=id)
    # print(data)

    try:
        networkPricingCode = data[0]['Pricing']['DistributorPriceCategoryCode']
        lossCode = data[0]['Pricing']['DistributorLossCategoryCode']
        mepCode = data[0]['Metering']['MeteringEquipmentProviderParticipantID']
        poc = data[0]['Network']['POC']
        customerCategory = {
            'DistributorPriceCategoryCode':networkPricingCode,
            'MeteringEquipmentProviderParticipantID':mepCode,
            'DistributorLossCategoryCode':lossCode,
            'POC':poc,
            }

        propertynameUnit = data[0]['Address']['PhysicalAddressUnit']
        propertynameNumber = data[0]['Address']['PhysicalAddressNumber']
        propertynameStreet = data[0]['Address']['PhysicalAddressStreet']
        propertynameSuburb = data[0]['Address']['PhysicalAddressSuburb']
        propertynameRegion = data[0]['Address']['PhysicalAddressRegion']

        propertyname = ('UNIT ' + propertynameUnit + ', ') if propertynameUnit != '' else ''
        propertyname = propertyname + ((propertynameNumber + ' ') if propertynameNumber != '' else '')
        propertyname = propertyname + ((propertynameStreet + ', ') if propertynameStreet != '' else '')
        propertyname = propertyname + ((propertynameSuburb + ', ') if propertynameSuburb != '' else '')
        propertyname = propertyname + ((propertynameRegion) if propertynameRegion != '' else '')
        propertyname = propertyname.title()

        id_status = [
            data[0]['ICPStatus'],           # Needs to be 2
            data[0]['Network']['NetworkParticipantID'],     # Needs to match one of NETWORK_CODES
            data[0]['Network']['ReconciliationType'],       # Does this need to be GN?
            networkPricingCode,     # Needs to match
            data[0]['Trader']['TraderSwitchInProgress'],        # Needs to be False
            data[0]['Trader']['ProfileCode'],
            data[0]['Trader']['DailyUnmeteredkWh'],             # Needs to be 0 or null
            mepCode,      # equals one of our listed MEP providers
            max([i['MeteringInstallationCategory'] for i in data[0]['Metering']['InstallationInformation']]),      # max category 1
            'HHR' in [i['MeteringInstallationType'] for i in data[0]['Metering']['InstallationInformation']],       # a HHR component exists
        ]

        # if customer has an HHR / AMI meter, and is a "Meter" Component Type (and not L-Control Device, or D-Data Storage)
        metering_components = [{x['MeteringComponentSerialNumber']:[x['MeterType'], x['AMIFlag'], x['ComponentType']]} for x in [i for j in [i['ComponentInformation'] for i in data[0]['Metering']['InstallationInformation']] for i in j]]
        metering_components = any([list(x.values())==[['HHR',True,'M']] for x in metering_components])
        id_status.append(metering_components)

        qs = NetworkPricingCategory.objects.all().distinct()
        qs = qs.values_list(*['price_category_code'], flat=True)
        DistributorPriceCategoryCode = list(qs)

        checklist = [
            [2],
            [i for i,j in NETWORK_CODES],
            [i for i,j in RECONCILIATION_TYPE],
            DistributorPriceCategoryCode,
            [False],
            ['HHR','PV1','RPS','HHM'],
            [''],
            [i for i,j in MEP_CODES],
            [1],
            [True],
            [True]
            ]

        # print([id_status[i] in v for i, v in enumerate(checklist)])

        if all([id_status[i] in v for i, v in enumerate(checklist)]):
            return 'CanSupply', customerCategory, propertyname, data
        else:
            return 'CannotSupply', customerCategory, propertyname, data
    except Exception as e:
        return 'ValidationFailed', [str(e)], None, data