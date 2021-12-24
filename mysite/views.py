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

    return {
        'seo_title': 'Tensor NZ: NZ\'s best power company for home or business',
        'seo_keywords': 'best power company, power compare, small business, business, office, commercial, power, NZ, Auckland, electricity, supplier, independent, retailer',
        'seo_description': 'Power by Tensor. A more affordable and fair power company for your home, business, or both. We provide you with choice, simplicity and innovation where energy, data and technology meet. Join us now to start making connections that matter.',
        # <-- Facebook Meta Tags -->
        'og_type': 'website',
        'og_title': 'Tensor NZ: Join NZ\'s best independent power company',
        'og_description': 'NZ\'s best independent power company. We provide you with choice, simplicity and innovation where energy, data and technology meet. Join us now to start making connections that matter.',
        # <-- Twitter Meta Tags -->
        'twitter_card':'summary_large_image',
        'twitter_title': 'Tensor NZ: Join NZ\'s best independent power company',
        'twitter_description': 'NZ\'s best independent power company. We provide you with choice, simplicity and innovation where energy, data and technology meet. Join us now to start making connections that matter.',
    }


