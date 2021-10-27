from customers.models import *
from switching.models import *
from network.models import *
from reconciliation.models import *
from django.shortcuts import render, redirect
from utils.models import *
from utils.inputs.choices import *
from utils.inputs.credentials import trader
import datetime, calendar
from django import forms
from utils.inputs.xerorequests import *
from reconciliation.tasks import raise_invoices
from django.contrib import messages

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class YearMonthForm(forms.Form):

    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)

def create_invoice(request):

    form = YearMonthForm()

    if 'apply' in request.POST:

        form = YearMonthForm(request.POST)

        if form.is_valid():

            cd = form.cleaned_data

            # Prepare invoice import file
            cd = form.cleaned_data
            b_month = int(cd.get('month'))
            b_year = int(cd.get('year'))

            json_response = raise_invoices(month=b_month,year=b_year)

            if json_response['Status']=='OK':
                messages.add_message(request, messages.SUCCESS, "Successfully added {} records to billing".format(len(json_response['Invoices'])))
            else:
                messages.add_message(request, messages.ERROR, str(json_response['Status']))
                return redirect('/admin/customers/')

    context = {
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create New Invoices",
    }

    return render(request, 'admin/confirm.html', context)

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


