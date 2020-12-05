from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from customers.models import MissingHalfHourReads
from switching.models import SwitchNotifications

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
        missing_data = MissingHalfHourReads.objects.all()
        switch_notifications = SwitchNotifications.objects.all()

        return {
            'missing_data': missing_data,
            'switch_notifications': switch_notifications,
        }
    else:
        return {
            'missing_data': MissingHalfHourReads.objects.none(),
            'switch_notifications': SwitchNotifications.objects.none(),
            }

