import http.client, urllib.request, urllib.parse, urllib.error, base64
import json
from utils.models import *
from utils.inputs.choices import *
from unidecode import unidecode
import re
import time

PRIMARY_KEY = 'e5caed19b44744b482961f47fe0d0d12'
SECONDARY_KEY = 'fc5ebb9ae2b14c18a8af0d74db6e143f'

def get_id_by_search(streetNumber, streetName, suburbOrTown, region, PRIMARY_KEY = PRIMARY_KEY):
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

def get_by_id(id, PRIMARY_KEY = PRIMARY_KEY):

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

def address_lookup(address, street_number, street_name, suburb, city, region):
    try:
        # if street # could not be found, get # from the 'address' field as the first digits
        if street_number=='':
            if ('/' in address) or ('-' in address):
                location = [a for a in address.split(' ') if ('/' in a or '-' in a)][0]
                location = location.split('/')[-1]
                street_number = location.split('-')[-1]
            elif ('/' not in address) and ('-' not in address):
                street_number = [a for a in re.sub("[^0-9]", "", address).split(' ') if a.isdigit()][0]
        elif street_number!='':
            if street_number.isdigit():
                street_number = street_number
            elif ('/' not in street_number) and ('-' not in street_number):
                street_number = re.sub("[^0-9]", "", street_number)
            else:
                street_number = street_number.split('/')[-1]
                street_number = street_number.split('-')[-1]
                street_number = re.sub("[^0-9]", "", street_number)
        # if suburb doesn't exist, just search for street # and name in city=='AUCKLAND'
        if suburb=='':
            suburb = ''
            city = 'AUCKLAND'
            region = ''
        # if suburb exist and it isn't incorrectly set to AUCKLAND, do normal search
        elif suburb.upper()!='AUCKLAND':
            suburb = ''
            city = city if city else region
            region = region
        else:
            suburb = ''
            city = 'AUCKLAND'
            region = region

        t_end = time.time() + 60 * 1        # 60 seconds timeout
        while True and (time.time() < t_end):
            property_choices = get_id_by_search(
                streetNumber=street_number,
                streetName=street_name,
                suburbOrTown=suburb,
                region=city)
            if not property_choices:
                # if nothing is returned by Registry, just search for # and street name
                property_choices = get_id_by_search(
                streetNumber=street_number,
                streetName=street_name,
                suburbOrTown='',
                region='AUCKLAND')
            if 'Code' in property_choices:
                # if 500 error is returned, try again, otherwise break loop
                if property_choices['Code']==500:
                    print('error')
                    continue
                else: break
            else: break
    except:
        property_choices = None
    
    return property_choices

def property_title(unit, number, street, suburb, region, property_desc):

    if (unit != ''):
        if (unit.isdigit()):
            property_name_ = 'UNIT ' +  unit + ', '
        elif (unit.isalpha() and len(unit)==1):
            property_name_ = 'UNIT ' +  unit + ', '
        else:
            property_name_ =  unit + ', '
    else:
        property_name_ = ''
    
    if (number != ''):
        if (number.isdigit()):
            property_name_ += number + ' '
        else:
            property_name_ += number + ', '
    else:
        property_name_ = ''
    
    property_name_ += ((street + ', ') if street != '' else '')
    property_name_ += ((suburb + ', ') if suburb != '' else '')
    property_name_ += ((region) if region != '' else '')
    property_name_ += ', ' + property_desc if property_desc!='' else ''
    property_name_ = property_name_.title()

    return property_name_

def validate_customer(id):
    # Checks ICP using Registry API whether ICP meets our requirements to be our customer
    # returns either 'OK', 'FAILED', or 'ValidationFailed'
    data = get_by_id(id=id)
    try:
        network_pricing_code = data[0]['Pricing']['DistributorPriceCategoryCode']
        loss_code = data[0]['Pricing']['DistributorLossCategoryCode']       
        mep_code = data[0]['Metering']['MeteringEquipmentProviderParticipantID']
        poc = data[0]['Network']['POC']
        customer_category = {
            'DistributorPriceCategoryCode':network_pricing_code,
            'MeteringEquipmentProviderParticipantID':mep_code,
            'DistributorLossCategoryCode':loss_code,
            'POC':poc,
            }

        property_name_unit = data[0]['Address']['PhysicalAddressUnit']
        property_name_number = data[0]['Address']['PhysicalAddressNumber']
        property_name_street = data[0]['Address']['PhysicalAddressStreet']
        property_name_suburb = data[0]['Address']['PhysicalAddressSuburb']
        property_name_region = data[0]['Address']['PhysicalAddressRegion']

        property_name_ = property_title(
                unit=property_name_unit,
                number=property_name_number,
                street=property_name_street,
                suburb=property_name_suburb,
                region=property_name_region,
                property_desc='')

        id_status = [
            data[0]['ICPStatus'],           # Needs to be 2
            data[0]['Network']['NetworkParticipantID'],     # Needs to match one of NETWORK_CODES
            data[0]['Network']['ReconciliationType'],       # Does this need to be GN?
            network_pricing_code,     # Needs to match
            data[0]['Trader']['TraderSwitchInProgress'],        # Needs to be False
            data[0]['Trader']['ProfileCode'],
            data[0]['Trader']['DailyUnmeteredkWh'],             # Needs to be 0 or null
            mep_code,      # equals one of our listed MEP providers
            max([i['MeteringInstallationCategory'] for i in data[0]['Metering']['InstallationInformation']]),      # max category 1
            'HHR' in [i['MeteringInstallationType'] for i in data[0]['Metering']['InstallationInformation']],       # a HHR component exists
        ]

        # if customer has an HHR / AMI meter, and is a "Meter" Component Type (and not L-Control Device, or D-Data Storage)
        metering_components = [{x['MeteringComponentSerialNumber']:[x['MeterType'], x['AMIFlag'], x['ComponentType']]} for x in [i for j in [i['ComponentInformation'] for i in data[0]['Metering']['InstallationInformation']] for i in j]]
        metering_components = any([list(x.values())==[['HHR',True,'M']] for x in metering_components])
        id_status.append(metering_components)

        qs = NetworkPricingCategory.objects.all().distinct()
        qs = qs.values_list(*['price_category_code'], flat=True)
        distributor_price_category_code = list(qs)

        conditions = {
            'icp_status': [1,2],
            'network_participant': [i for i,j in NETWORK_CODES],
            'reconciliation_type': [i for i,j in RECONCILIATION_TYPE],
            'network_pricing_code': distributor_price_category_code,
            'trader_switch': [False],
            'profile': ['HHR','PV1','RPS','HHM','GXP','SBL','SFI'],     # profile classes with 1.1 (HHR) or 1.4 (follows RPS) seems to be OK
            'unmetered_load': [''],
            'mep': [i for i,j in MEP_CODES],
            'max_meter_installation': [1,2],
            'hhr_meter_exists': [True],
            'hhr_is_meter_type_m': [True]
        }

        compare_result = [id_status[i] in v for i, v in enumerate(list(conditions.values()))]
        failed_conditions = [i for i, x in enumerate(compare_result) if not x]
        
        # Get failed conditions
        if failed_conditions:
            failed_conditions = [list(conditions.keys())[i] for i in failed_conditions]

        if all(compare_result):
            result = {
                'outcome': 'OK',
                'failed_conditions': failed_conditions,
                'customer_category': customer_category,
                'property_name': property_name_,
                'data': data,
            }
            return result
        else:
            result = {
                'outcome': 'FAILED',
                'failed_conditions': failed_conditions,
                'customer_category': customer_category,
                'property_name': property_name_,
                'data': data,
            }
            return result
    except Exception as e:
        print(e)
        result = {
                'outcome': 'ValidationFailed',
                'failed_conditions': [],
                'customer_category': [str(e)],
                'property_name': None,
                'data': data,
            }
        return result