from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from customers.models import EventNotifications
from customers.models import MissingHalfHourReads
from switching.models import RegistryNotifications
from switching.models import SwitchNotifications
from network.models import NetworkNotifications
from reconciliation.models import ReconciliationNotifications

# Create your views here.
def index(request):
    return render(request, 'personal/home.html')

# basic html page for generic content pages
def prices(request):
    return render(request, 'personal/prices.html')

def terms(request):
    return render(request, 'personal/terms.html')

def privacy(request):
    return render(request, 'personal/privacy.html')

def contact(request):
    return render(request, 'personal/basic.html', {'content':['If you would like to contact us, please email us at', 'info@3tcompany.co.nz']})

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

