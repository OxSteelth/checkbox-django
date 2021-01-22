from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage, BadHeaderError
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib import messages

from customers.models import EventNotifications
from customers.models import MissingHalfHourReads
from switching.models import RegistryNotifications
from switching.models import SwitchNotifications
from network.models import NetworkNotifications
from reconciliation.models import ReconciliationNotifications

from utils.models import *
from utils.inputs.choices import *
from .forms import ContactForm, JoinForm, SelectPropertyForm
from utils.inputs.registryapi import getIDBySearch, getByID

# Create your views here.
def index(request):
    return render(request, 'personal/home.html')

# basic html page for generic content pages
def prices(request):
    return render(request, 'personal/prices.html')

def outages(request):
    return render(request, 'personal/outages.html')

def terms(request):
    return render(request, 'personal/terms.html')

def privacy(request):
    return render(request, 'personal/privacy.html')


def contact(request):
    if request.method == 'GET':
        form = ContactForm()
    else:
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            replyto = form.cleaned_data['from_email']
            address = form.cleaned_data['address']
            message = form.cleaned_data['message']
            body = "Name: " +  name + "\n"      \
                   + "Contact: " + replyto + "\n"    \
                   + "Address: " +  address + "\n"      \
                   + "Message: " + message
            try:
                msg = EmailMessage(
                    'Website contact',
                    body,
                    [],
                    ['info@3tcompany.co.nz'],
                    [],
                    reply_to=[replyto],
                    headers={'Message-ID': 'CheckBox'},
                    )
                msg.send()

            except BadHeaderError:
                return HttpResponse('Invalid header found.')
            messages.success(request, 'Email sent!')
            return redirect('/contact/')
    return render(request, "personal/contact.html", {'form': form})

def join(request):
    if request.method == 'GET':
        form = JoinForm()

    else:
        form = JoinForm(request.POST)

        if form.is_valid() and request.method=='POST':

            street_number = form.cleaned_data['street_number']
            street_name = form.cleaned_data['street_name']
            suburb = form.cleaned_data['suburb']
            city = form.cleaned_data['city']

            property_choices = getIDBySearch(
                streetNumber=street_number,
                streetName=street_name,
                suburbOrTown=suburb,
                region=city)

            if property_choices:
                request.session['property_choices'] = property_choices
                return redirect('/join/select_property/')

            else:
                messages.success(request, "Sorry, we couldn't find your property. Please contact us directly.")
                return redirect('/contact/')
                    
    return render(request, "personal/join.html", {'form': form})


def select_property(request):

    data = request.session['property_choices']

    properties = {x['ICPIdentifier']: 
        x['Address']['PhysicalAddressNumber'] + ' ' + x['Address']['PhysicalAddressStreet'] + ' ' +
        x['Address']['PhysicalAddressSuburb'] + ' ' + x['Address']['PhysicalAddressRegion'] + ' ' +
        x['Address']['PropertyNameOrDescription'] + ' ' +
        x['ICPIdentifier'
        ] for x in data}
    properties = [(i, properties[i]) for i in properties]

    form = SelectPropertyForm(properties)

    if request.method == 'POST':

        form = SelectPropertyForm(data=request.POST, propertyList=properties)

        if form.is_valid():

            property_name = form.cleaned_data['property_name']
            print(property_name)
            data = getByID(id=property_name)
            print(data)

            try:
                id_status = [
                    data[0]['ICPStatus'],           # Needs to be 2
                    data[0]['Network']['NetworkParticipantID'],     # Needs to match one of NETWORK_CODES
                    data[0]['Network']['ReconciliationType'],       # Does this need to be GN?
                    data[0]['Pricing']['DistributorPriceCategoryCode'],     # Needs to match
                    data[0]['Trader']['TraderSwitchInProgress'],        # Needs to be False
                    data[0]['Trader']['ProfileCode'],
                    data[0]['Trader']['DailyUnmeteredkWh'],             # Needs to be 0 or null
                    data[0]['Metering']['MeteringEquipmentProviderParticipantID'],      # equals one of our listed MEP providers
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
                    ['HHR','PV1','RPS'],
                    [''],
                    [i for i,j in MEP_CODES],
                    [1],
                    [True],
                    [True]
                    ]

                print([id_status[i] in v for i, v in enumerate(checklist)])

                if all([id_status[i] in v for i, v in enumerate(checklist)]):
                    messages.success(request, "We're able to supply you with power. Fill in the form below and we'll get in touch.")
                    return redirect('/contact/')
                
                else:
                    messages.info(request, "Unfortunately, we're unable to supply you with power at this time. Please try again later.")
                    return redirect('/join/')
            except:
                messages.info(request, "Oops, something's gone wrong. Please try again.")
                return redirect('/join/')

    context = {
        'form': form,
    }

    return render(request, 'personal/select_property.html', context)

def notification_context(request):
    if request.user.is_authenticated:

        event_notifications = EventNotifications.objects.all()
        missing_data = MissingHalfHourReads.objects.all()
        registry_notifications = RegistryNotifications.objects.all()
        switch_notifications = SwitchNotifications.objects.all()
        network_notifications = NetworkNotifications.objects.all()
        reconciliation_notifications = ReconciliationNotifications.objects.all()


        return {
            'event_notifications': event_notifications,
            'missing_data': missing_data,
            'registry_notifications': registry_notifications,
            'switch_notifications': switch_notifications,
            'network_notifications': network_notifications,
            'reconciliation_notifications': reconciliation_notifications,
        }
    else:
        return {
            'event_notifications': EventNotifications.objects.none(),
            'missing_data': MissingHalfHourReads.objects.none(),
            'registry_notifications': RegistryNotifications.objects.none(),
            'switch_notifications': SwitchNotifications.objects.none(),
            'network_notifications': NetworkNotifications.objects.none(),
            'reconciliation_notifications': ReconciliationNotifications.objects.none(),
            }

