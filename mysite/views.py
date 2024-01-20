from customers.models import *
from switching.models import *
from network.models import *
from reconciliation.models import *
from utils.models import *
from utils.inputs.choices import *
from utils.inputs.credentials import trader
from utils.inputs.xerorequests import *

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

    # Enter default meta tags here - used if no specific meta tags are provided for individual pages/views

    return {
        'seo_title': 'Tensor NZ: Powering NZ\'s Open Energy Network. Your First-Class, Digital-First Power Company',
        'seo_keywords': 'best power company, power companies compare, small business, business, office, commercial, power provider, NZ, Auckland, electricity supplier, NZ owned independent retailer',
        'seo_description': 'NZ\'s first-class, digital-first power company. Tensor provides you with choice, simplicity and innovation where energy, data and technology meet. Join us in building a smarter energy future, together.',
        # <-- Facebook Meta Tags -->
        'og_type': 'website',
        'og_title': 'Tensor NZ: Powering NZ\'s Open Energy Network. Your First-Class, Digital-First Power Company',
        'og_description': 'NZ\'s first-class, digital-first power company. Tensor provides you with choice, simplicity and innovation where energy, data and technology meet. Join us in building a smarter energy future, together.',
        # <-- Twitter Meta Tags -->
        'twitter_card':'summary_large_image',
        'twitter_title': 'Tensor NZ: Powering NZ\'s Open Energy Network. Your First-Class, Digital-First Power Company',
        'twitter_description': 'NZ\'s first-class, digital-first power company. Tensor provides you with choice, simplicity and innovation where energy, data and technology meet. Join us in building a smarter energy future, together.',
    }


