from django.db.models.functions.datetime import TruncDate
from django.http.response import JsonResponse
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib.auth.decorators import login_required
from gocardless_pro.errors import InvalidStateError
from rest_framework import serializers
from personal.decorators import allowed_users
from django.core.mail import EmailMessage, BadHeaderError, message
from django.http import HttpResponse
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.template.loader import get_template
from django.urls import reverse

from .models import NewCustomerSignUp
from customers.models import *
from switching.models import *
from network.models import *
from reconciliation.models import *

from utils.models import *
from utils.inputs.choices import *
from .forms import ContactForm, JoinForm, SelectPropertyForm, NewCustomerSignUpForm
from utils.inputs.registryapi import getIDBySearch, validateICPAsCustomer
from utils.inputs.credentials import trader

import requests
import re
import time, datetime
from django.db.models import Sum, Avg
import gocardless_pro
import stripe

from rest_framework.decorators import api_view
from rest_framework.response import Response
from .serializers import HalfHourReadsSerializer, RetailPriceComponentSerializer

# API views
@api_view(['GET', 'POST'])
def property_search(request):

    if request.method == 'POST':

        print(request.data['place']['address_components'])

        formatted_address = request.data['place']['formatted_address']
        street_number = request.data['place']['address_components'][0]['long_name']
        route = request.data['place']['address_components'][1]['long_name']
        sublocality_level_1 = request.data['place']['address_components'][2]['long_name']
        locality = request.data['place']['address_components'][3]['long_name']
        administrative_area_level_1 = request.data['place']['address_components'][4]['long_name']
        # country = request.data['place']['address_components'][5]['long_name']
        # postal_code = request.data['place']['address_components'][6]['long_name']

        try:
            # if street # could not be found, get street # from 'address' field as first digits
            if street_number=='':
                unitNumber = [str(s) for s in formatted_address.split(' ')][0]
                unitNumber = unitNumber.split('/')[-1]
                unitNumber = unitNumber.split('-')[-1]
                street_number = [s for s in unitNumber if s.isdigit()][0]

            elif street_number!='':
                street_number = street_number
            
            # if suburb doesn't exist, just search for street # and name in city=='AUCKLAND'
            if sublocality_level_1=='':
                suburb = ''
                city = 'AUCKLAND'
                region = ''
                
            # if suburb exists and it isn't incorrectly set to AUCKLAND, do normal search
            elif all([sublocality_level_1!='', sublocality_level_1.upper()!='AUCKLAND']):
                suburb = sublocality_level_1
                city = administrative_area_level_1 
                region = locality

            street_name = route

            t_end = time.time() + 60 * 1        # 60 seconds timeout
            while True and (time.time() < t_end):
                property_choices = getIDBySearch(
                    streetNumber=street_number,
                    streetName=street_name,
                    suburbOrTown=suburb,
                    region=city)
                if not property_choices:
                    # if nothing is returned by Registry, just search for # and street name
                    property_choices = getIDBySearch(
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
      
        res = Response(property_choices)

        return res

@api_view(['GET', 'POST'])
def check_icp(request):

    if request.method == 'POST':

        t_end = time.time() + 60 * 1
        while True and (time.time() < t_end):
            result, customer_category, property_name, data = validateICPAsCustomer(id=str(request.data['id']))
                       
            if 'Code' in data:
                if data['Code']==500:
                    continue
                else: break
            else: break
        
        if result=='CanSupply':

            # get customer plan info
            try:
                customer_plan = RetailPricePlan.objects.values_list('customer_category', flat=True).get(
                    networkcategory=customer_category['DistributorPriceCategoryCode'],
                    mepcode=customer_category['MeteringEquipmentProviderParticipantID'],
                    poc=customer_category['POC'],
                )
                customer_price = RetailPriceComponent.objects.values(*['item_code','uom','rate']).filter(
                    customer_category__customer_category=customer_plan,
                )
                serializer = RetailPriceComponentSerializer(customer_price, many=True)

                augmented_data = [{
                    'result': result,
                    'property_name': property_name,
                    'registry_data': data,
                    'retail_data': list(serializer.data),
                }]

                res = Response(augmented_data)

            except (IndexError, RetailPricePlan.DoesNotExist) as e:
                
                res = Response(e)

        elif (result == 'CannotSupply') or (result == 'ValidationFailed'):

            augmented_data = list(data)

            augmented_data = [{
                    'result': result,
                    'property_name': property_name,
                    'registry_data': data,
                    'retail_data': None,
                }]
            
            res = Response(augmented_data)

    return res

@login_required
@allowed_users(allowed_roles=['customer'])
@api_view(['GET'])
def api_data(request):
    # Get the user and icp identifier
    customer = request.user.customers
    customer = customer.icp_identifier

    # run the query to retrieve customer data
    qs = HalfHourReads.objects.filter(icp_identifier__icp_identifier=customer)    # one user to one customer relationship only
    qs = qs.annotate(from_date=TruncDate('from_datetime'),)
    # retrieve only past fortnight of data
    fortnight_week = datetime.date.today() + datetime.timedelta(weeks=-10)
    qs = qs.filter(from_date__gte=fortnight_week)
    # group by function
    qs = qs.values('from_date','meter_serial_number','energy_flow_direction',)       # note * unpacks arguements from list, ** unpacks a dict
    qs = qs.annotate(total=Sum('consumption_value'))
    qs = qs.values('from_date','meter_serial_number','energy_flow_direction','total',).order_by('from_date')
    # run the json data serializer
    serializer = HalfHourReadsSerializer(qs, many=True)

    return Response(serializer.data)



# Create your views here.
def address_lookup(form):

    try:
        # if street # could not be found, get street # from 'address' field as first digits
        if form.cleaned_data['street_number']=='':
            unitNumber = [str(s) for s in form.cleaned_data['address'].split(' ')][0]
            unitNumber = unitNumber.split('/')[-1]
            unitNumber = unitNumber.split('-')[-1]
            street_number = [s for s in unitNumber if s.isdigit()][0]
        elif form.cleaned_data['street_number']!='':
            street_number = form.cleaned_data['street_number']
                            
        # if suburb doesn't exist, just search for street # and name in city=='AUCKLAND'
        if form.cleaned_data['suburb']=='':
            suburb = ''
            city = 'AUCKLAND'
            region = ''
        # if suburb exist and it isn't incorrectly set to AUCKLAND, do normal search
        elif all([form.cleaned_data['suburb']!='', form.cleaned_data['suburb'].upper()!='AUCKLAND']):
            suburb = form.cleaned_data['suburb']
            city = form.cleaned_data['city'] 
            region = form.cleaned_data['region']

        street_name = form.cleaned_data['street_name']

        t_end = time.time() + 60 * 1        # 60 seconds timeout
        while True and (time.time() < t_end):
            property_choices = getIDBySearch(
                streetNumber=street_number,
                streetName=street_name,
                suburbOrTown=suburb,
                region=city)
            if not property_choices:
                # if nothing is returned by Registry, just search for # and street name
                property_choices = getIDBySearch(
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


def index(request):

    request.session.clear_expired()

    if request.method == 'GET':
        form = JoinForm()

    else:
        form = JoinForm(request.POST)

        if form.is_valid() and request.method=='POST':
            
            print(form.cleaned_data)

            ''' reCAPTCHA validation '''
            recaptcha_response = request.POST.get('g-recaptcha-response')
            
            data = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': recaptcha_response
            }
            
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            print(result)

            ''' if reCAPTCHA returns True '''
            if result['success']:

                property_choices = address_lookup(form)

                if property_choices:
                    # create list of property choices from specific match
                    request.session['property_choices'] = property_choices
                else:
                    if 'property_choices' in request.session:
                        del request.session['property_choices']
                    messages.info(request, "Sorry, we couldn't find your property. Please enter your ICP below or contact us directly.")

                return redirect('/join/select_property/')

            else:
                ''' if reCAPTCHA returns False '''
                messages.error(request, 'Invalid reCAPTCHA. Please try again.')
                return redirect('/')
        
        else:
            print(form.errors)
            messages.error(request, "Oops, something's gone wrong. Please try again.")
            return redirect('/join')



    context = {
        'form': form,
        'seo_title': '3T POWER NZ | The independent power company for your home or business',
        'seo_description': 'Join NZ\'s best independent power company for your business. A more affordable and fair power company. We\'re focused on a simple, transparent power service that prioritises our customers above all else. Whether you\'re moving to a new site or starting a new business, we can talk through some options to find out what\'s right for you.',
        'recaptcha_site_key':settings.GOOGLE_RECAPTCHA_SITE_KEY
        }

    return render(request, 'personal/home.html', context)

# basic html page for generic content pages
def prices(request):

    context = {
        'seo_title': 'Prices and Rates | 3T POWER NZ',
        'seo_description': 'Switch to a more affordable and fair power company for your business. We offer a range of pricing plans that can best meet our customer\'s needs. Whether you\'re moving to a new site, or running a business, we can always talk through some options to find what\'s right for you.',
        }

    return render(request, 'personal/prices.html', context)

def outages(request):

    context = {
        'seo_title': 'Outages and Faults | 3T POWER NZ',
        'seo_description': 'Switch your business to a more affordable and fair power company. An outage can be caused by many things such as planned power outage, a storm, a localised fault to the lines, or a widespread outage.',
        }

    return render(request, 'personal/outages.html', context)

def terms(request):

    context = {
        'seo_title': 'Terms and Conditions | 3T POWER NZ',
        'seo_description': 'NZ\'s best power company for your business. There\'s a bunch of legal stuff that we need to lay out for you if you\'re to be our customer. This is to protect yourself and us, and to make sure everything runs smoothly. Carefully read the customer contract below to make sure you understand everything. If you have any questions, let us know so we can help clarify it for you.',
        }

    return render(request, 'personal/terms.html', context)

def privacy(request):

    context = {
        'seo_title': 'Privacy Policy | 3T POWER NZ',
        'seo_description': 'Switch your business to a more affordable and fair power company now. Business power that fits your needs. This privacy policy outlines how 3T POWER collects and manages personal information that you provide to us',
        }

    return render(request, 'personal/privacy.html', context)

def contact(request):
    if request.method == 'GET':
        form = ContactForm()
    else:
        form = ContactForm(request.POST)
        if form.is_valid():
			
            ''' reCAPTCHA validation '''
            recaptcha_response = request.POST.get('g-recaptcha-response')
            
            data = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': recaptcha_response
            }
            
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            print(result)

            ''' if reCAPTCHA returns True '''
            if result['success']:

                firstname = form.cleaned_data['firstname']
                lastname = form.cleaned_data['lastname']
                replyto = form.cleaned_data['email']
                address = form.cleaned_data['address']
                msg = form.cleaned_data['message']

                try:
                    ctx = {
                        'firstname':firstname,
                        'lastname':lastname,
                        'message':msg,
                        'replyto':replyto,
                        'address':address,
                    }
                    message = get_template('personal/contactmail.html').render(ctx)
                    msg = EmailMessage(
                        'A new enquiry has come through',
                        message,
                        [],
                        ['info@3tcompany.co.nz'],
                        [],
                        reply_to=[replyto],
                        headers={'Message-ID': 'CheckBox'},
                        )
                    msg.content_subtype = "html"  # Main content is now text/html
                    msg.send()

                    # form.save()

                except BadHeaderError:
                    return HttpResponse('Invalid header found.')
                messages.success(request, 'Your message has been sent! We\'ll get in touch with you as soon as possible.')

            else:
                ''' if reCAPTCHA returns False '''
                messages.error(request, 'Invalid reCAPTCHA. Please try again.')
            
            return redirect('/')

    context = {
        'form': form,
        'seo_title': 'Contact Us | 3T POWER NZ',
        'seo_description': 'Join NZ\'s best independent power company for your business. More affordable and fair power rates. A simple and transparent service that prioritises our customers above all else. Hit us up for a friendly chat with one of our team.',
        'recaptcha_site_key':settings.GOOGLE_RECAPTCHA_SITE_KEY
        }

    return render(request, "personal/contact.html", context)

def join(request):
    request.session.clear_expired()

    if request.method == 'GET':
        form = JoinForm()

    else:
        form = JoinForm(request.POST)

        if form.is_valid() and request.method=='POST':
            
            print(form.cleaned_data)

            ''' reCAPTCHA validation '''
            recaptcha_response = request.POST.get('g-recaptcha-response')
            
            data = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': recaptcha_response
            }
            
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            print(result)

            ''' if reCAPTCHA returns True '''
            if result['success']:

                property_choices = address_lookup(form)

                if property_choices:
                    # create list of property choices from specific match
                    request.session['property_choices'] = property_choices
                else:
                    if 'property_choices' in request.session:
                        del request.session['property_choices']
                    messages.info(request, "Sorry, we couldn't find your property. Please enter your ICP below or contact us directly.")

                return redirect('/join/select_property/')

            else:
                ''' if reCAPTCHA returns False '''
                messages.error(request, 'Invalid reCAPTCHA. Please try again.')
                return redirect('/')
        
        else:
            print(form.errors)
            messages.error(request, "Oops, something's gone wrong. Please try again.")
            return redirect('/join')

    context = {
        'form': form,
        'seo_title': 'Join Us | 3T POWER NZ',
        'seo_description': 'NZ\'s best power company for your business. Switch your business now to a more affordable and fair power company. Check your address to see if we can supply your business with power.',
        'recaptcha_site_key':settings.GOOGLE_RECAPTCHA_SITE_KEY
        }

    return render(request, "personal/join.html", context)


def select_property(request):
    request.session.clear_expired()

    if 'property_choices' in request.session:
        try:
            data = request.session['property_choices']
            properties = {
                x['ICPIdentifier']: 
                (('UNIT ' + x['Address']['PhysicalAddressUnit'] + ', ') if x['Address']['PhysicalAddressUnit'] != '' else '') +
                x['Address']['PhysicalAddressNumber'] + ' ' + x['Address']['PhysicalAddressStreet'] + ' ' +
                x['Address']['PhysicalAddressSuburb'] + ' ' + x['Address']['PhysicalAddressRegion'] + ' ' +
                x['Address']['PropertyNameOrDescription'] + ' ' +
                x['ICPIdentifier'
                ] for x in data
            }
            properties = [(i, properties[i]) for i in properties]
            properties.append(('ICP', 'None of the above? Enter your ICP below.'))
        except TypeError:
            messages.info(request, "Oops, something's gone wrong. Please try again.")
            return redirect('/join/')
    else:
        properties = [('ICP', "Use your ICP below")]

    form = SelectPropertyForm(properties)

    if request.method == 'POST':

        form = SelectPropertyForm(data=request.POST, propertyList=properties)

        if form.is_valid():
            if form.cleaned_data['property_name'] == 'ICP':
                customericp = form.cleaned_data['icp_identifier']
                
                t_end = time.time() + 60 * 1
                while True and (time.time() < t_end):
                    result, customerCategory, propertyName, data = validateICPAsCustomer(id=customericp)
                    if 'Code' in data:
                        if data['Code']==500:
                            continue
                        else: break
                    else: break

            else:
                customericp = form.cleaned_data['property_name']

                t_end = time.time() + 60 * 1
                while True and (time.time() < t_end):
                    result, customerCategory, property_name, data = validateICPAsCustomer(id=customericp)
                    if 'Code' in data:
                        if data['Code']==500:
                            continue
                        else: break
                    else: break

            # successful validation
            if result=='CanSupply':
                request.session['customericp'] = customericp
                
                # _,a = properties[[a for a,b in properties].index(customericp)]
                request.session['property_name'] = property_name
                request.session['customercategory'] = customerCategory

                messages.success(request, 'Unfortunately we are not currently taking on any further customers at this stage. Please try again at a later date.')
                # messages.success(request, "We're able to supply you with power. Please fill in the form below and we'll get in touch.")
                return redirect('/join/select_property/signup/')
            
            # Error messages follow:
            elif result=='CannotSupply':

                messages.info(request, "Unfortunately, we're unable to supply you with power at this time. Please try again later.")
                return redirect('/')

            elif result=='ValidationFailed':

                messages.info(request, "Oops, something's gone wrong. Please try again.")
                return redirect('/join/')

    context = {
        'form': form,
        'seo_title': 'Join Us | Select Property | 3T POWER NZ',
        'seo_description': 'Switch to a more affordable and fair power company for your business. A simple transparent power service that prioritises our customers above all else. Hit us up for a friendly chat with one of our team.',
        }

    return render(request, 'personal/select_property.html', context)


def signup(request):
    request.session.clear_expired()

    property_name = request.session['property_name']
    customericp = request.session['customericp']
    planCategory = request.session['customercategory']

    try:

        proposed_plan = RetailPricePlan.objects.get(
            networkcategory=planCategory['DistributorPriceCategoryCode'],
            mepcode=planCategory['MeteringEquipmentProviderParticipantID'],
            poc=planCategory['POC'],
        )
        customerquote = list(RetailPriceComponent.objects.values_list(*['uom','rate']).filter(
            customer_category__customer_category=proposed_plan,
        ))

        fixd_con, vari_kwh = [item for item in customerquote if 'CON' in item][0][1], [item for item in customerquote if 'KWH' in item][0][1]
    except (IndexError, RetailPricePlan.DoesNotExist):
        proposed_plan = None
        fixd_con, vari_kwh = None, None

    if request.method == 'GET':
        form = NewCustomerSignUpForm(initial={
            'icp_identifier': customericp,
            'address': property_name,
            'proposed_plan': proposed_plan,
            })
    elif request.method == 'POST':
        form = NewCustomerSignUpForm(request.POST)
        if form.is_valid():
			
            ''' reCAPTCHA validation '''
            recaptcha_response = request.POST.get('g-recaptcha-response')
            
            data = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': recaptcha_response
            }
            
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            print(result)

            ''' if reCAPTCHA returns True '''
            if result['success']:

                try:
                    customer_obj = form.save()
                    return redirect('customer_payment', pk=customer_obj.id)

                except Exception as e:
                    print(e)
                    messages.error(request, "Oops, something's gone wrong. Please try again.")

            else:
                ''' if reCAPTCHA returns False '''
                messages.error(request, "Oops, something's gone wrong. Please try again.")
            

    context = {
        'property_name': property_name,
        'icp': customericp,
        'proposed_plan': proposed_plan,
        'fixedcharge': fixd_con,
        'variablecharge': vari_kwh,
        'form': form,
        'seo_title': 'Sign Up | 3T POWER NZ',
        'seo_description': 'Switch to a more affordable and fair power company for your business. A simple transparent power service that prioritises our customers above all else. Hit us up for a friendly chat with one of our team.',
        'recaptcha_site_key':settings.GOOGLE_RECAPTCHA_SITE_KEY,
        }

    return render(request, 'personal/signup.html', context)


@csrf_exempt
def customer_payment(request, pk):

    customer_obj = NewCustomerSignUp.objects.get(id=pk)

    network = RetailPricePlan.objects.values_list('network', flat=True).get(
            customer_category=customer_obj.proposed_plan,
        )
    network = dict(NETWORK_CODES)[network]

    customerquote = list(RetailPriceComponent.objects.values_list(*['uom','rate']).filter(
        customer_category__customer_category=customer_obj.proposed_plan,
    ))

    if customerquote:
        fixd_con, vari_kwh = [item for item in customerquote if 'CON' in item][0][1], [item for item in customerquote if 'KWH' in item][0][1]
    else:
        fixd_con, vari_kwh = None, None

    if request.method == 'POST':

        print('Stripe function called')

        # Initialise Stripe
        stripe.api_key = settings.STRIPE_SECRET
        data = json.loads(request.body)
        print(data)

        # Create a customer to assign card details
        customer = stripe.Customer.create(
            name = str(customer_obj.firstname) + ' ' + str(customer_obj.lastname),
            email = customer_obj.email,
            phone = customer_obj.phone,
            address = {'line1': customer_obj.address},
            metadata={
                'icp_identifier': customer_obj.icp_identifier,
                'proposed_plan': customer_obj.proposed_plan
                })
        # Create PaymentIntent with amount and currency
        intent = stripe.PaymentIntent.create(
            amount=499,
            currency='nzd',
            payment_method_types=['card'],
            customer=customer['id'],
            description='Sign Up Deposit 4.99',
            receipt_email=customer_obj.email,
            statement_descriptor='3T POWER NZ',
            metadata={
                'icp_identifier': customer_obj.icp_identifier,
                'signup_request_id': customer_obj.id,
                'proposed_plan': customer_obj.proposed_plan
                },
        )

        try:
            return JsonResponse({
                'publishableKey': 'your test publishable key',
                'clientSecret': intent.client_secret
            })
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=403)

    context = {
        'property_name': customer_obj.address,
        'icp': customer_obj.icp_identifier,
        'variablecharge': vari_kwh,
        'fixedcharge':  fixd_con,
        'customer_obj': customer_obj,
        'stripe_publish': settings.STRIPE_PUBLISHABLE
    }
    
    return render(request, 'personal/payment.html', context)


def direct_debit_payment(request, pk):

    customer_obj = NewCustomerSignUp.objects.get(id=pk)
    # Initialise GoCardless
    client = gocardless_pro.Client(
        access_token=settings.GC_ACCESS_TOKEN,
        environment='sandbox')  # Change this to 'live' when you are ready to go live.

    domain = 'http://' + request.get_host() if request.get_host()=='127.0.0.1:8000' else 'https://' + request.get_host()
    reverse_url = reverse('complete_debit', kwargs={'pk': customer_obj.id})
    
    redirect_flow = client.redirect_flows.create(params={
        "description": str(customer_obj.proposed_plan),
        "session_token": "SESS_" + str(customer_obj.icp_identifier).lower(),
        "success_redirect_url": domain + reverse_url,
        "prefilled_customer": {
            "given_name": str(customer_obj.firstname),
            "family_name": str(customer_obj.lastname),
            "email": str(customer_obj.email),
        },
    })

    # Redirects user to GoCardless hosted url
    redirect_link = redirect_flow.redirect_url
    
    return redirect(redirect_link)

def complete_debit(request, pk):

    customer_obj = NewCustomerSignUp.objects.get(id=pk)
    # Page render info
    customer_obj = NewCustomerSignUp.objects.get(id=pk)
    network = RetailPricePlan.objects.values_list('network', flat=True).get(
            customer_category=customer_obj.proposed_plan,
        )
    network = dict(NETWORK_CODES)[network]
    customerquote = list(RetailPriceComponent.objects.values_list(*['uom','rate']).filter(
        customer_category__customer_category=customer_obj.proposed_plan,
    ))
    if customerquote:
        fixd_con, vari_kwh = [item for item in customerquote if 'CON' in item][0][1], [item for item in customerquote if 'KWH' in item][0][1]
    else:
        fixd_con, vari_kwh = None, None

    # Initialise GoCardless
    client = gocardless_pro.Client(
        access_token=settings.GC_ACCESS_TOKEN,
        environment='sandbox')  # Change this to 'live' when you are ready to go live.

    # Return user to payment confirmed page once GC API returns successful payment mandate
    try:
        # Complete the redirect flow to finish setting up the customer
        redirect_id = request.GET.urlencode()

        complete_flow = client.redirect_flows.complete(redirect_id.split('=')[1], params={
            "session_token": "SESS_" + str(customer_obj.icp_identifier).lower()
            })

        # Update customer details with required metadata for tracking
        client.customers.update(
            complete_flow.links.customer, params={
                "phone_number": '+64' + customer_obj.phone[1:] if customer_obj.phone[3]!='+64' else customer_obj.phone,
                "metadata": {
                    "icp_identifier": str(customer_obj.icp_identifier),
                    "proposed_address": str(customer_obj.address),
                    'signup_request_id': str(customer_obj.id),
                }
            }
        )

        # Create a payment using newly created mandate
        payment_outcome = client.payments.create(params={
            "amount": 499,
            "currency": "NZD",
            "metadata": {
                "icp_identifier": str(customer_obj.icp_identifier),
                "address": str(customer_obj.address),
                'signup_request_id': str(customer_obj.id),
            },
            "retry_if_possible": True,
            "links": {
                "mandate": complete_flow.links.mandate
            }
            })

        # Email confirmation
        try:
            # send email to customer once payment is confirmed
            replyto = 'info@3tcompany.co.nz'

            ctx = {
                'firstname': customer_obj.firstname,
                'property_name': customer_obj.address,
                'icp': customer_obj.icp_identifier,
                'network': network,
                'fixed_price': fixd_con,
                'var_price': vari_kwh,
                'urlhome': reverse('index'),
                'urlterms': reverse('terms'),
                'urlprivacy': reverse('privacy'),
                'urloutages': reverse('outages'),
                'replyto': replyto,
            }
            message = get_template('personal/signupmail.html').render(ctx)
            msg = EmailMessage(
                'Welcome to 3T POWER',
                message,
                [],
                [customer_obj.email],
                ['info@3tcompany.co.nz'],
                reply_to=[replyto],
                headers={'Message-ID': 'CheckBox'},
                )
            msg.content_subtype = "html"  # Main content is now text/html
            msg.send()

            messages.success(request, 'Your request has been sent! We\'ll get started on your switch and will let you know if we need any further information.')

            return redirect('/')

        except BadHeaderError:

            messages.error(request, "Oops, something's gone wrong. Please try again.")

            return HttpResponse('Invalid header found.')

    except InvalidStateError as e:
        
        print('An error occurred, ', e)
        messages.error(request, 'Oops, something\'s gone wrong. Please try again')
        
        return redirect('customer_payment', customer_obj.id)


def complete_credit(request, pk):

    if request.method == 'POST':

        # Page render info
        customer_obj = NewCustomerSignUp.objects.get(id=pk)
        network = RetailPricePlan.objects.values_list('network', flat=True).get(
                customer_category=customer_obj.proposed_plan,
            )
        network = dict(NETWORK_CODES)[network]
        customerquote = list(RetailPriceComponent.objects.values_list(*['uom','rate']).filter(
            customer_category__customer_category=customer_obj.proposed_plan,
        ))
        if customerquote:
            fixd_con, vari_kwh = [item for item in customerquote if 'CON' in item][0][1], [item for item in customerquote if 'KWH' in item][0][1]
        else:
            fixd_con, vari_kwh = None, None

        # Payment payload return
        data = json.loads(request.POST.get("payload"))

        if (data['status'] != 'succeeded'):
            
            messages.info(request, 'Oops, something\'s gone wrong, please try again')
            
            return redirect('customer_payment', customer_obj.id)

        else:
            # Email confirmation
            try:
                # send email to customer once payment is confirmed
                replyto = 'info@3tcompany.co.nz'

                ctx = {
                    'firstname': customer_obj.firstname,
                    'property_name': customer_obj.address,
                    'icp': customer_obj.icp_identifier,
                    'network': network,
                    'fixed_price': fixd_con,
                    'var_price': vari_kwh,
                    'urlhome': reverse('index'),
                    'urlterms': reverse('terms'),
                    'urlprivacy': reverse('privacy'),
                    'urloutages': reverse('outages'),
                    'replyto': replyto,
                }
                message = get_template('personal/signupmail.html').render(ctx)
                msg = EmailMessage(
                    'Welcome to 3T POWER',
                    message,
                    [],
                    [customer_obj.email],
                    ['info@3tcompany.co.nz'],
                    reply_to=[replyto],
                    headers={'Message-ID': 'CheckBox'},
                    )
                msg.content_subtype = "html"  # Main content is now text/html
                msg.send()

                messages.success(request, 'Your request has been sent! We\'ll get started on your switch and will let you know if we need any further information.')

                return redirect('/')

            except BadHeaderError:

                messages.error(request, "Oops, something's gone wrong. Please try again.")

                return HttpResponse('Invalid header found.')


def notification_context(request):
    if request.user.is_authenticated:

        event_notifications = EventNotifications.objects.all()
        missing_data = MissingHalfHourReads.objects.all()
        registry_notifications = RegistryNotifications.objects.all()
        switch_notifications = SwitchNotifications.objects.filter(defaulting_participant=trader)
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

def seo_attr(request):

    return {
        'seo_title': '3T POWER NZ: Join NZ\'s best independent power company',
        'seo_keywords': 'best power company, small business, business, office, commercial, power, NZ, Auckland, electricity, supplier, independent, retailer',
        'seo_description': 'NZ\'s best independent power company. A more affordable and fair power company for your business. We use the latest data and cloud services to bill you against only what you use.',
        # <-- Facebook Meta Tags -->
        'og_type': 'website',
        'og_title': '3T POWER NZ: Join NZ\'s best independent power company',
        'og_description': 'NZ\'s best independent power company. A more affordable and fair power company for your business. We use the latest data and cloud services to bill you against only what you use.',
        # <-- Twitter Meta Tags -->
        'twitter_card':'summary_large_image',
        'twitter_title': '3T POWER NZ: Join NZ\'s best independent power company',
        'twitter_description': 'NZ\'s best independent power company. A more affordable and fair power company for your business. We use the latest data and cloud services to bill you against only what you use.',
    }


@login_required
@allowed_users(allowed_roles=['customer'])
def account(request):       # Customer dashboard for viewing consumption data
    customer = request.user.customers
    account = {}
    fromDate = datetime.date.today().replace(day=1)       # datetime.date.today().replace(day=1)
    account['currentMth'] = fromDate.strftime("%B %Y")

    # Get retail pricing plan information
    qsCON = RetailPriceComponent.objects.filter(customer_category=customer.customer_category, uom='CON').values_list('rate',flat=True)
    qsKWH = RetailPriceComponent.objects.filter(customer_category=customer.customer_category, uom='KWH').values_list('rate',flat=True)
    
    account['CON'] = round(qsCON[0],4)
    account['KWH'] = round(qsKWH[0],4)
    account['planName'] = re.sub(r"\([^()]*\)", "", str(customer.customer_category))

    try:
        latest_date = HalfHourReads.objects.filter(icp_identifier__icp_identifier=customer).values('from_datetime').order_by('-from_datetime')[0]
        latest_date = latest_date['from_datetime'].date()
        # Average kWh per day
        qsAvgKWH = HalfHourReads.objects.filter(icp_identifier__icp_identifier=customer)    # one user to one customer relationship
        qsAvgKWH = qsAvgKWH.annotate(from_date=TruncDate('from_datetime'),)
        qsAvgKWH = qsAvgKWH.filter(from_date__gte=datetime.date.today() + datetime.timedelta(weeks=-4))     # average calculated over prev 4 weeks
        qsAvgKWH = qsAvgKWH.values('from_date', 'meter_serial_number', 'energy_flow_direction',)
        qsAvgKWH = qsAvgKWH.annotate(subtotal=Sum('consumption_value')).aggregate(total=Avg('subtotal'))
        if qsAvgKWH['total']==None:
            qsAvgKWH['total']=0
        # Invoice amounts month to date
        mtdInvoiceKWH = HalfHourReads.objects.filter(icp_identifier__icp_identifier=customer)
        mtdInvoiceKWH = mtdInvoiceKWH.annotate(from_date=TruncDate('from_datetime'),)
        mtdInvoiceKWH = mtdInvoiceKWH.filter(from_date__gte=fromDate, from_date__lte=latest_date)
        mtdInvoiceKWH = mtdInvoiceKWH.values('meter_serial_number', 'energy_flow_direction',)
        mtdInvoiceKWH = mtdInvoiceKWH.aggregate(total=Sum('consumption_value'))
        if mtdInvoiceKWH['total']==None:
            mtdInvoiceKWH['total']=0
        mtdAmount = (mtdInvoiceKWH['total'] * qsKWH[0]) + (max((latest_date - fromDate).days + 1,0) * qsCON[0])
        account['MTD_KWH'] = round(mtdAmount,2)
        account['avgdailykwh'] = round(qsAvgKWH['total'],2)
    except:
        account['MTD_KWH'] = ''
        account['avgdailykwh'] = ''
   
    context = {
        'account': account,
        'customer': customer,
        'seo_title': 'My Account | 3T POWER NZ',
        'seo_description': 'Switch your business to a more affordable and fair power company now. Business power that fits your needs. This privacy policy outlines how 3T POWER collects and manages personal information that you provide to us',
        }

    return render(request, 'personal/account.html', context)



