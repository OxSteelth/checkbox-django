from django.shortcuts import render, redirect
from django.contrib import messages
from sqlalchemy import create_engine
from django.conf import settings

from django.db.models import Sum, Min, Max, F, Q, Case, When, Value
from django.db.models.functions import TruncDate, Concat
from django.db.models.functions.datetime import ExtractDay
from django.db.models.fields import DecimalField

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from customers.models import *
from customers.resource import *
from customers.forms import *
import pandas as pd
from tablib import Dataset
import datetime
import pytz
import csv

# Create your views here.

def deleteEventNotification(request, pk):
    
    notification_file = EventNotifications.objects.get(id=pk)

    if request.method == "POST":
        notification_file.delete()
        messages.info(request, 'Notification deleted')
        return redirect('/customers/')
    
    context = {
        's_rows':notification_file,
        }

    return render(request, 'customers/delete.html', context)

@login_required
def updateEventNotification(request, pk):

    notification_file = EventNotifications.objects.get(id=pk)
    form = EventNotificationsForm(instance=notification_file)

    if request.method == 'POST':
        form = EventNotificationsForm(request.POST, instance=notification_file)

        if form.is_valid():

            form.save()
            return redirect('/customers/')

    context = {"form": form}

    return render(request, 'customers/update.html', context)

def deleteCustomer(request, pk):
    
    customer = Customers.objects.get(id=pk)

    if request.method == "POST":
        customer.delete()
        messages.info(request, 'Customer deleted')
        return redirect('/customers/')
    
    context = {
        's_rows':customer,
        }

    return render(request, 'customers/delete.html', context)

@login_required
def updateCustomer(request, pk):

    customer = Customers.objects.get(id=pk)
    form = CustomersForm(instance=customer)

    if request.method == 'POST':
        form = CustomersForm(request.POST, instance=customer)

        if form.is_valid():

            form.save()
            return redirect('/customers/')

    context = {"form": form}

    return render(request, 'customers/update.html', context)


@login_required
def index(request):

    customers_object = Customers.objects.all().order_by('-start_date')
    notifications_object = EventNotifications.objects.all().order_by('-date_received')
    missing_data = MissingHalfHourReads.objects.all().order_by('from_datetime')

    context = {
        'customers_object':customers_object,
        'notifications_object':notifications_object,
        'missing_data':missing_data,
        }

    return render(request, 'customers/home.html', context)


@login_required
def createNewCustomer(request):

    form = CustomersForm()

    if request.method == 'POST':
        form = CustomersForm(request.POST)

        if form.is_valid():

            form.save()
            messages.success(request, "Customer successfully created!")
            return redirect('/customers/')

    context = {"form": form}

    return render(request, 'customers/create.html', context)

@login_required
def exportCustomers(request):

    form = YearMonthForm(request.POST)

    if request.method == 'POST':

        if form.is_valid():
            
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            fields = [
                'customer_no',
                'customer_firstname',
                'customer_lastname',
                'phone',
                'mobile',
                'email',
                'start_date',
                'address_unit',
                'address_number',
                'address_street',
                'address_suburb',
                'address_town',
                'address_postcode',
                'address_region',
            ]

            qs = Customers.objects.filter(
                start_date__year=billing_year,
                start_date__month=billing_month,
                )

            # Construct data frame
            qs = qs.values(*fields,)
            qs.order_by(*fields,)
            df = pd.DataFrame(list(qs))

            hdr = fields

            ## EXPORT CSV
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)

            writer.writerow(hdr)

            ts = str(billing_month).zfill(2) + str(billing_year)

            for entry in df.values.tolist():
                writer.writerow(entry)
            response['Content-Disposition'] = 'attachment; filename='+ 'CustomersAsAt_' + ts + '.csv'

            return response


    context = {"form": form}

    return render(request, 'customers/export.html', context)


@login_required
def raiseInvoices(request):

    form = YearMonthForm(request.POST)

    if request.method == 'POST':

        if form.is_valid():

            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            # Preparing the data

            fields = [
                'icp_identifier__address_property_name',
                'icp_identifier__address_suburb',
                'icp_identifier__address_postcode',
                'icp_identifier__address_region',
                'icp_identifier__email',
                'icp_identifier__icp_identifier',
                'icp_identifier__poc',
                'icp_identifier__network',
                'icp_identifier__customer_no',
                'energy_flow_direction',
                'icp_identifier__customer_category__retailpricecomponent__item_code',
                'icp_identifier__customer_category__retailpricecomponent__uom',
                'icp_identifier__customer_category__retailpricecomponent__retail_price_category',
                'icp_identifier__customer_category__retailpricecomponent__rate',
            ]

            # query dataset for billing month and network
            qs = HalfHourReads.objects.filter(
                from_datetime__year=billing_year,
                from_datetime__month=billing_month,
                )

            # Construct data frame
            qs = qs.values(*fields,)
            qs = qs.annotate(
                name=Concat('icp_identifier__customer_firstname', Value(' '), 'icp_identifier__customer_lastname'),
                address_line1 = Concat('icp_identifier__address_unit',Value(' '),'icp_identifier__address_number',Value(' '),'icp_identifier__address_street'),
                start_date=TruncDate(Min('from_datetime')),
                end_date=TruncDate(Max('to_datetime')),
                unit=Sum('consumption_value'),
                )
    
            qs = qs.annotate(
                invoice_amount = Case(
                    When(icp_identifier__customer_category__retailpricecomponent__uom='CON', then=ExtractDay(TruncDate('end_date')) - ExtractDay(TruncDate('start_date')) + 1),
                    When(icp_identifier__customer_category__retailpricecomponent__uom='KWH', then='unit'),
                    output_field=DecimalField(),)
            )

            qs.order_by(*fields,)

            df = pd.DataFrame(list(qs))

            for i, val in enumerate(df.columns.values):
                col_name = val[max(0,val.rfind('__')):].replace('__','')
                df.columns.values[i] = col_name

            cols = ['name','customer_no','network','poc','email','address_property_name','address_line1','address_suburb','address_region','address_postcode','icp_identifier','start_date','end_date','item_code','uom','energy_flow_direction','retail_price_category','invoice_amount', 'rate']
            # Strip leading and trailing white space
            df['name'] = df['name'].apply(lambda x: x.lstrip())
            df['name'] = df['name'].apply(lambda x: x.rstrip())
            df['address_line1'] = df['address_line1'].apply(lambda x: x.lstrip())
            df['address_line1'] = df['address_line1'].apply(lambda x: x.rstrip())
            df = df[cols]
            hdr = ['NAME', 'CUSTOMER_NO', 'NETWORK', 'POC', 'EMAIL', 'PROPERTY_NAME', 'ADDRESS', 'SUBURB', 'REGION', 'POSTCODE', 'ICP_ID', 'START_DATE', 'END_DATE', 'ITEM_CODE', 'UOM', 'FLOW_DIRECTION', 'CUSTOMER_CATEGORY', 'QUANTITY', 'UNITAMOUNT']
            # Need to add in manually: *InvoiceDate, *DueDate, InventoryItemCode, *Description, *UnitAmount, BrandingTheme

            ## EXPORT CSV
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)

            writer.writerow(hdr)

            ts = str(billing_month).zfill(2) + str(billing_year)

            for entry in df.values.tolist():
                writer.writerow(entry)
            response['Content-Disposition'] = 'attachment; filename='+ 'TaxInvoice_' + ts + '.csv'

            return response

    context = {"form": form}

    return render(request, 'customers/export.html', context)




@login_required
def estimate(request, pk):
    row_obj = MissingHalfHourReads.objects.get(id=pk)

    if request.method == "POST":

        def firstFunc():
            # If midnight read available for either side of present day, apportion based on daily consumption, evenly spread across missing intervals
            exante_obj = MidnightReads.objects.get(
                channel_total_at_datetime__year=(row_obj.from_datetime - pd.DateOffset(days=1)).year,
                channel_total_at_datetime__month=(row_obj.from_datetime - pd.DateOffset(days=1)).month,
                channel_total_at_datetime__day=(row_obj.from_datetime - pd.DateOffset(days=1)).day,

                icp_identifier__icp_identifier=row_obj.icp_identifier,
                meter_serial_number=row_obj.meter_serial_number,
                channel_number=row_obj.channel_number,
                logical_channel=row_obj.logical_channel,
                rcc_period=row_obj.rcc_period,
                energy_flow_direction=row_obj.energy_flow_direction,
                )

            expost_obj = MidnightReads.objects.get(
                channel_total_at_datetime__year=(row_obj.from_datetime + pd.DateOffset(days=1)).year,
                channel_total_at_datetime__month=(row_obj.from_datetime + pd.DateOffset(days=1)).month,
                channel_total_at_datetime__day=(row_obj.from_datetime + pd.DateOffset(days=1)).day,

                icp_identifier__icp_identifier=row_obj.icp_identifier,
                meter_serial_number=row_obj.meter_serial_number,
                channel_number=row_obj.channel_number,
                logical_channel=row_obj.logical_channel,
                rcc_period=row_obj.rcc_period,
                energy_flow_direction=row_obj.energy_flow_direction,
                )

            daily_change = (float(expost_obj.channel_total_read) - float(exante_obj.channel_total_read)) / 2

            start_time = datetime.datetime(
                year=row_obj.from_datetime.year,
                month=row_obj.from_datetime.month,
                day=row_obj.from_datetime.day,
                hour=23,
                minute=59,
                )
            
            end_time = datetime.datetime(
                year=row_obj.from_datetime.year,
                month=row_obj.from_datetime.month,
                day=row_obj.from_datetime.day,
                hour=0,
                minute=0,
                )

            timezone = pytz.timezone(settings.TIME_ZONE)
            start_time = timezone.localize(start_time)
            end_time = timezone.localize(end_time)
            obj_datetime = timezone.localize(row_obj.from_datetime)

            total_time = start_time - end_time
            total_intervals = int(round(total_time.seconds / 60 / 60)) * 2
            
            value = round(daily_change / total_intervals, 4)
            row_obj.consumption_value = value
            row_obj.uom = exante_obj.uom
            
            row_obj.hhr_flag = 'Y'
            row_obj.reading_type = 'E'
            row_obj.to_datetime = row_obj.from_datetime + pd.DateOffset(minutes=29, seconds=59)
            
            td = obj_datetime - end_time
            int_datetime = int(((td.seconds / 60) / 30) + 1)
            row_obj.interval_number = int_datetime
            
            row_obj.save()
            messages.success(request, 'Estimate used midnight read')

        def secondFunc():
            # If no midnight read available, use Register Reads
            exante_obj = RegisterReads.objects.get(
                timestamp__year=(row_obj.from_datetime - pd.DateOffset(days=1)).year,
                timestamp__month=(row_obj.from_datetime - pd.DateOffset(days=1)).month,
                timestamp__day=(row_obj.from_datetime - pd.DateOffset(days=1)).day,

                icp_identifier__icp_identifier=row_obj.icp_identifier,
                meter_serial_number=row_obj.meter_serial_number,
                register_number=row_obj.channel_number,
                logical_channel=row_obj.logical_channel,
                rcc_period=row_obj.rcc_period,
                energy_flow_direction=row_obj.energy_flow_direction,
                )

            expost_obj = RegisterReads.objects.get(
                timestamp__year=(row_obj.from_datetime + pd.DateOffset(days=1)).year,
                timestamp__month=(row_obj.from_datetime + pd.DateOffset(days=1)).month,
                timestamp__day=(row_obj.from_datetime + pd.DateOffset(days=1)).day,

                icp_identifier__icp_identifier=row_obj.icp_identifier,
                meter_serial_number=row_obj.meter_serial_number,
                register_number=row_obj.channel_number,
                logical_channel=row_obj.logical_channel,
                rcc_period=row_obj.rcc_period,
                energy_flow_direction=row_obj.energy_flow_direction,
                )

            daily_change = (float(expost_obj.value) - float(exante_obj.value)) / 2

            start_time = datetime.datetime(
                year=row_obj.from_datetime.year,
                month=row_obj.from_datetime.month,
                day=row_obj.from_datetime.day,
                hour=23,
                minute=59,
                )
            
            end_time = datetime.datetime(
                year=row_obj.from_datetime.year,
                month=row_obj.from_datetime.month,
                day=row_obj.from_datetime.day,
                hour=0,
                minute=0,
                )

            timezone = pytz.timezone(settings.TIME_ZONE)
            start_time = timezone.localize(start_time)
            end_time = timezone.localize(end_time)
            obj_datetime = timezone.localize(row_obj.from_datetime)

            total_time = start_time - end_time
            total_intervals = int(round(total_time.seconds / 60 / 60)) * 2
            
            value = round(daily_change / total_intervals, 4)
            row_obj.consumption_value = value
            row_obj.uom = exante_obj.uom
            
            row_obj.hhr_flag = 'Y'
            row_obj.reading_type = 'E'
            row_obj.to_datetime = row_obj.from_datetime + pd.DateOffset(minutes=29, seconds=59)
            
            td = obj_datetime - end_time
            int_datetime = int(((td.seconds / 60) / 30) + 1)
            row_obj.interval_number = int_datetime
            
            row_obj.save()
            messages.success(request, 'Estimate using register reads')

        def thirdFunc():
            # If no Midnight or Register Reads available, use most recent weekday with actual data:
            PrevWeekValue = HalfHourReads.objects.filter(
                        # from_datetime__year=(row_obj.from_datetime).year,
                        # from_datetime__month=(row_obj.from_datetime).month,

                        from_datetime__hour=(row_obj.from_datetime).hour,
                        from_datetime__minute=(row_obj.from_datetime).minute,
                        from_datetime__second=(row_obj.from_datetime).second,

                        from_datetime__week_day=[1,2,3,4,5,6,7,1][row_obj.from_datetime.isoweekday()],

                        icp_identifier__icp_identifier=row_obj.icp_identifier,
                        meter_serial_number=row_obj.meter_serial_number,
                        channel_number=row_obj.channel_number,
                        logical_channel=row_obj.logical_channel,
                        rcc_period=row_obj.rcc_period,
                        energy_flow_direction=row_obj.energy_flow_direction,
                ).order_by('-from_datetime').first()

            row_obj.consumption_value = PrevWeekValue.consumption_value
            row_obj.uom = PrevWeekValue.uom
            
            row_obj.hhr_flag = PrevWeekValue.hhr_flag
            row_obj.reading_type = 'E'
            row_obj.to_datetime = row_obj.from_datetime + pd.DateOffset(minutes=29, seconds=59)

            start_time = datetime.datetime(
                year=row_obj.from_datetime.year,
                month=row_obj.from_datetime.month,
                day=row_obj.from_datetime.day,
                hour=0,
                minute=0,
                )

            timezone = pytz.timezone(settings.TIME_ZONE)
            start_time = timezone.localize(start_time)
            from_time = timezone.localize(row_obj.from_datetime)
            td = from_time - start_time
            interval = int(((td.total_seconds() / 60) / 30) + 1)
            row_obj.interval_number = interval
            row_obj.save()
            messages.success(request, 'Estimate used latest half hour read')

        funcs = [firstFunc, secondFunc, thirdFunc]
        
        for f in funcs:
            try:
                f()
        
            except Exception as e:
                print('Error: ', e)

            else:
                break
        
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
    
    return render(request, 'customers/update_data.html', context)