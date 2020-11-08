from customers.forms import NotificationsForm
from django.shortcuts import render, redirect
from sqlalchemy import create_engine
from django.conf import settings

from django.contrib.auth.decorators import login_required

from customers.models import *
from customers.resource import *
import pandas as pd
from tablib import Dataset
import datetime

# Create your views here.
@login_required
def index(request):

    missing_data = MissingHalfHourReads.objects.all().order_by('-from_datetime')
    notifications = Notifications.objects.all().order_by('-date_added')

    context = {
        'missing_data':missing_data,
        'notifications':notifications,
        }

    return render(request, 'customers/home.html', context)

@login_required
def updateNotification(request, pk):

    nt = Notifications.objects.get(id=pk)
    form = NotificationsForm(instance=nt)

    if request.method == 'POST':
        form = NotificationsForm(request.POST, instance=nt)

        if form.is_valid():

            form.save()
            return redirect('/customers/')

    context = {"form": form}

    return render(request, 'customers/form.html', context)

@login_required
def deleteNotification(request, pk):

    notification = Notifications.objects.get(id=pk)

    if request.method == "POST":
        notification.delete()
        return redirect('/customers/')
    
    context = {
        'notification':notification,}

    return render(request, 'customers/delete.html', context)

@login_required
def estimate(request, pk):
    row_obj = MissingHalfHourReads.objects.get(id=pk)

    if request.method == "POST":

        # If midnight read available for either side of present day, apportion based on daily consumption, evenly spread across missing intervals
        exante_obj = RegisterReads.objects.get(
            timestamp__year=(row_obj.from_datetime - pd.DateOffset(days=1)).year,
            timestamp__month=(row_obj.from_datetime - pd.DateOffset(days=1)).month,
            timestamp__day=(row_obj.from_datetime - pd.DateOffset(days=1)).day,

            icp_identifier__icp_identifier=row_obj.icp_identifier,
            meter_serial_number=row_obj.meter_serial_number,
            register_number=row_obj.channel_number,
            energy_flow_direction=row_obj.energy_flow_direction,
            )

        expost_obj = RegisterReads.objects.get(
            timestamp__year=(row_obj.from_datetime + pd.DateOffset(days=1)).year,
            timestamp__month=(row_obj.from_datetime + pd.DateOffset(days=1)).month,
            timestamp__day=(row_obj.from_datetime + pd.DateOffset(days=1)).day,

            icp_identifier__icp_identifier=row_obj.icp_identifier,
            meter_serial_number=row_obj.meter_serial_number,
            register_number=row_obj.channel_number,
            energy_flow_direction=row_obj.energy_flow_direction,
            )

        daily_change = (float(expost_obj.value) - float(exante_obj.value)) / 2

        x = datetime.datetime(
            year=row_obj.from_datetime.year,
            month=row_obj.from_datetime.month,
            day=row_obj.from_datetime.day,
            hour=23,
            minute=59,
            )
        
        y = datetime.datetime(
            year=row_obj.from_datetime.year,
            month=row_obj.from_datetime.month,
            day=row_obj.from_datetime.day,
            hour=0,
            minute=0,
            )

        z = x - y
        intervals = int(round(z.seconds / 60 / 60)) * 2
        
        value = round(daily_change / intervals, 4)
        row_obj.consumption_value = value
        row_obj.uom = exante_obj.uom
        
        row_obj.logical_channel = exante_obj.logical_channel
        row_obj.rcc_period = exante_obj.rcc_period
        row_obj.hhr_flag = 'Y'
        row_obj.reading_type = 'E'
        row_obj.to_datetime = row_obj.from_datetime + pd.DateOffset(minutes=29, seconds=59)
        
        a = row_obj.from_datetime - y
        int_datetime = int(((a.seconds / 60) / 30) + 1)
        row_obj.interval_number = int_datetime
        
        row_obj.save()

        # If no midnight reads available, second order estimate:
        # estimate based on the same day of week using most recent week with actual data
        # TBC
        
        return redirect('/customers/')    

    context = {'row_obj':row_obj,
        }
    
    return render(request, 'customers/estimate.html', context)


@login_required
def update(request, pk):
    new_obj = MissingHalfHourReads.objects.get(id=pk)

    if request.method == "POST":
        
        row_entry = HalfHourReads(
            icp_identifier = new_obj.icp_identifier,
            meter_serial_number = new_obj.meter_serial_number,
            logical_channel = new_obj.logical_channel,
            channel_number = new_obj.channel_number,
            rcc_period = new_obj.rcc_period,
            energy_flow_direction = new_obj.energy_flow_direction,
            interval_number = new_obj.interval_number,
            from_datetime = new_obj.from_datetime,
            to_datetime = new_obj.to_datetime,
            consumption_value = new_obj.consumption_value,
            reading_type = new_obj.reading_type,
            uom = new_obj.uom,
            hhr_flag = new_obj.hhr_flag,
        )

        row_entry.save()
        new_obj.delete()

        return redirect('/customers/')

    context = {'new_obj':new_obj,
        }
    
    return render(request, 'customers/update.html', context)