from django.shortcuts import render
from .models import * 
from switching.models import *
from django.contrib.auth.decorators import login_required

#-------------------(DETAIL/LIST VIEWS) -------------------

@login_required
def index(request):

    # List of files sitting in 'validation'
    # List of files sitting in 'upload'

    # List of rows sitting in reconciliation models to approve and upload

    notifications = Notifications.objects.all().order_by('-date_added')


    context = {'notifications':notifications,

        }


    return render(request, 'dash/home.html', context)

