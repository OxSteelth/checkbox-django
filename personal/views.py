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

from .forms import ContactForm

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

