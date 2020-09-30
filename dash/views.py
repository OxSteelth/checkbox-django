from django.shortcuts import render
from .models import * 
from switching.models import *
from django.contrib.auth.decorators import login_required

#-------------------(DETAIL/LIST VIEWS) -------------------

@login_required
def index(request):

    # List of files sitting in 'validation'
    # List of files sitting in 'upload'

    # List of rows sitting in switching models to approve and upload
    # List of rows sitting in reconciliation models to approve and upload

    notifications = Notifications.objects.all().order_by('-date_added')

    switch_nt = NTSwitch.objects.all().order_by('-transfer_date')
    switch_an = ANSwitch.objects.all().order_by('-transfer_date')
    switch_nw = NWSwitch.objects.all().order_by('-icp_identifier')
    switch_aw = AWSwitch.objects.all().order_by('-icp_identifier')
    switch_ac = ACSwitch.objects.all().order_by('-actual_transfer_date')
    switch_cs = CSSwitch.objects.all().order_by('-transfer_date')
    switch_rr = RRSwitch.objects.all().order_by('-transfer_date')

    context = {'notifications':notifications,
        'switch_nt':switch_nt,
        'switch_an':switch_an,
        'switch_nw':switch_nw,
        'switch_aw':switch_aw,
        'switch_ac':switch_ac,
        'switch_cs':switch_cs,
        'switch_rr':switch_rr,
        }


    return render(request, 'dash/home.html', context)

