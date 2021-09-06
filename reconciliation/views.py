from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from django.contrib import messages
from django.http import HttpResponse
from django.db.models import F, Q, Sum
from django.db.models.functions import TruncMonth
from django import forms

from utils.inputs.reconciliation import *
from utils.inputs.credentials import *

import pandas as pd
from tablib import Dataset
import datetime, calendar
import csv

from reconciliation.models import *
from reconciliation.resource import *
from reconciliation.forms import *


# NOTIFICATIONS
@login_required
@allowed_users(allowed_roles=['admin'])
def deleteRecNotification(request, pk):
    
    rec_object = ReconciliationNotifications.objects.get(id=pk)

    if request.method == 'POST':

        rec_object.delete()

        return redirect('/reconciliation/')

    context = {
        's_rows':rec_object,
        }

    return render(request, 'reconciliation/deleteview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updateRecNotification(request, pk):

    notification_file = ReconciliationNotifications.objects.get(id=pk)
    form = ReconciliationNotificationsForm(instance=notification_file)

    if request.method == 'POST':
        form = ReconciliationNotificationsForm(request.POST, instance=notification_file)

        if form.is_valid():

            form.save()
            return redirect('/reconciliation/')

    context = {"form": form}

    return render(request, 'reconciliation/form.html', context)


# Main reconciliation home page
@login_required
@allowed_users(allowed_roles=['admin'])
def home(request):

    # Network notifications
    notifications_object = ReconciliationNotifications.objects.all().order_by('-date_received')

    # HHRVOLS TABLE
    trading_intervals = ['tp_quantity_' + str(i) for i in range(1,51)]
    fields = ['date_label']
    fields.extend([f.name for f in HHRVols._meta.get_fields()][1:9])

    hhrvols_object = HHRVols.objects.all().order_by('-date')
    hhrvols_object = hhrvols_object.annotate(
            date_label=TruncMonth('date')
        ).values(
            *fields,
        ).annotate(
            checksum=Sum('checksum'),
        ).order_by(
            *fields,
        )
    # ICPDAYS AND BILLED TABLES
    icpdays_object = ICPDays.objects.all().order_by('consumption_period')
    billed_object = Billed.objects.all().order_by('consumption_period')

    # HHRAGGR TABLE
    hhraggr_object = HHRAggr.objects.all().order_by('consumption_period')

    form = HeaderForm(request.POST)

    if request.method=='POST':

        s_rows_hhrvols = request.POST.getlist('s_rows_hhrvols')
        s_rows_hhrvols = [s_rows_hhrvols[i].split() for i, value in enumerate(s_rows_hhrvols,0)]

        s_rows_icpdays = request.POST.getlist('s_rows_icpdays')
        s_rows_icpdays = [s_rows_icpdays[i].split() for i, value in enumerate(s_rows_icpdays,0)]

        s_rows_billed = request.POST.getlist('s_rows_billed')
        s_rows_billed = [s_rows_billed[i].split() for i, value in enumerate(s_rows_billed,0)]

        s_rows_hhraggr = request.POST.getlist('s_rows_hhraggr')
        s_rows_hhraggr = [s_rows_hhraggr[i].split() for i, value in enumerate(s_rows_hhraggr,0)]

        request.session['s_rows_hhrvols'] = s_rows_hhrvols
        request.session['s_rows_icpdays'] = s_rows_icpdays
        request.session['s_rows_billed'] = s_rows_billed
        request.session['s_rows_hhraggr'] = s_rows_hhraggr


        if 'export_hhrvols' in request.POST:

            if 's_rows_hhrvols' in request.session and request.session['s_rows_hhrvols']!=[]:
                s_rows_hhrvols = request.session['s_rows_hhrvols']
                messages.info(request, [s for s in s_rows_hhrvols])
                return redirect('/reconciliation/export_hhrvols/')

            elif 's_rows_hhrvols' not in request.session or request.session['s_rows_hhrvols']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'send_hhrvols' in request.POST:

            if 's_rows_hhrvols' in request.session and request.session['s_rows_hhrvols']!=[]:
                s_rows_hhrvols = request.session['s_rows_hhrvols']
                messages.info(request, [s for s in s_rows_hhrvols])
                return redirect('/reconciliation/send_hhrvols/')

            elif 's_rows_hhrvols' not in request.session or request.session['s_rows_hhrvols']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'delete_hhrvols' in request.POST:

            if 's_rows_hhrvols' in request.session and request.session['s_rows_hhrvols']!=[]:
                s_rows_hhrvols = request.session['s_rows_hhrvols']
                messages.info(request, [s for s in s_rows_hhrvols])
                return redirect('/reconciliation/delete_hhrvols/')

            elif 's_rows_hhrvols' not in request.session or request.session['s_rows_hhrvols']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

            return redirect('/reconciliation/')

        if 'export_icpdays' in request.POST:

            if 's_rows_icpdays' in request.session and request.session['s_rows_icpdays']!=[]:
                s_rows_icpdays = request.session['s_rows_icpdays']
                messages.info(request, [s for s in s_rows_icpdays])
                return redirect('/reconciliation/export_icpdays/')

            elif 's_rows_icpdays' not in request.session or request.session['s_rows_icpdays']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'send_icpdays' in request.POST:

            if 's_rows_icpdays' in request.session and request.session['s_rows_icpdays']!=[]:
                s_rows_icpdays = request.session['s_rows_icpdays']
                messages.info(request, [s for s in s_rows_icpdays])
                return redirect('/reconciliation/send_icpdays/')

            elif 's_rows_icpdays' not in request.session or request.session['s_rows_icpdays']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'export_billed' in request.POST:

            if 's_rows_billed' in request.session and request.session['s_rows_billed']!=[]:
                s_rows_billed = request.session['s_rows_billed']
                messages.info(request, [s for s in s_rows_billed])
                return redirect('/reconciliation/export_billed/')

            elif 's_rows_billed' not in request.session or request.session['s_rows_billed']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'send_billed' in request.POST:

            if 's_rows_billed' in request.session and request.session['s_rows_billed']!=[]:
                s_rows_billed = request.session['s_rows_billed']
                messages.info(request, [s for s in s_rows_billed])
                return redirect('/reconciliation/send_billed/')

            elif 's_rows_billed' not in request.session or request.session['s_rows_billed']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'export_hhraggr' in request.POST:

            if 's_rows_hhraggr' in request.session and request.session['s_rows_hhraggr']!=[]:
                s_rows_hhraggr = request.session['s_rows_hhraggr']
                messages.info(request, [s for s in s_rows_hhraggr])
                return redirect('/reconciliation/export_hhraggr/')

            elif 's_rows_hhraggr' not in request.session or request.session['s_rows_hhraggr']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

        if 'send_hhraggr' in request.POST:

            if 's_rows_hhraggr' in request.session and request.session['s_rows_hhraggr']!=[]:
                s_rows_hhraggr = request.session['s_rows_hhraggr']
                messages.info(request, [s for s in s_rows_hhraggr])
                return redirect('/reconciliation/send_hhraggr/')

            elif 's_rows_hhraggr' not in request.session or request.session['s_rows_hhraggr']==[]:
                messages.warning(request,'No session data')
                return redirect('/reconciliation/')

    context={
        'form':form,
        'hhrvols_object':hhrvols_object,
        'icpdays_object':icpdays_object,
        'billed_object':billed_object,
        'hhraggr_object':hhraggr_object,
        'notifications_object':notifications_object,
    }


    return render(request, 'reconciliation/home.html', context)


# EXPORT VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def export_hhrvols(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_hhrvols']

            dt_range = [[datetime.datetime.strptime(item[0],'%m/%Y'),
                        datetime.datetime.strptime(item[0],'%m/%Y') + pd.offsets.MonthEnd(0)] for item in s_rows]

            billing_month = max(d[0].month for d in dt_range)
            billing_year = max(d[0].year for d in dt_range)

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = HHRVols.objects.filter(
                poc__in=[item[1] for item in s_rows],
                network__in=[item[2] for item in s_rows],
                rec_type__in=[item[3] for item in s_rows],
                rec_participant__in=[item[4] for item in s_rows],
                profiles__in=[item[5] for item in s_rows],
                loss_category_code__in=[item[6] for item in s_rows],
                flow_direction__in=[item[7] for item in s_rows],
                dedicated_nsp__in=[item[8] for item in s_rows],
                )

            date_query = Q(date__range=dt_range[0])

            for t in dt_range[1:]:
                date_query |= Q(date__range=t)

            qs = qs.filter(date_query).order_by('date',)

            all_fields = [f.name for f in HHRVols._meta.get_fields()]

            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)
            df.iloc[:,8] = pd.to_datetime(df.iloc[:,8])
            df.iloc[:,8] = df.iloc[:,8].dt.strftime('%d/%m/%Y')

            # removes intervals 49/50 if all NaN
            cols = ['tp_quantity_49','tp_quantity_50']
            filtered_cols = df.loc[:, cols].dropna(axis=1).columns
            dropped_cols = [col for col in cols if col not in filtered_cols]
            new_cols = [col for col in df if col not in dropped_cols]
            df = df[new_cols]

            # add header and set up filename structure
            data, ts = add_header(trader=trader, process_identifier='HHRVOLS', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'HHRVOLS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## EXPORT CSV
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)
            for entry in data:
                writer.writerow(entry)
            response['Content-Disposition'] = 'attachment; filename='+ s_filename

            return response


    return render(request, 'reconciliation/exportview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def export_icpdays(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_icpdays']

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = ICPDays.objects.filter(
                id__in=[item[0] for item in s_rows],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in ICPDays._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            # Setting up the df
            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            data, ts = add_header(trader=trader, process_identifier='ICPDAYS', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'ICPDAYS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## EXPORT CSV
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)
            for entry in data:
                writer.writerow(entry)
            response['Content-Disposition'] = 'attachment; filename='+ s_filename

            return response


    return render(request, 'reconciliation/exportview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def export_billed(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_billed']

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = Billed.objects.filter(
                id__in=[item[0] for item in s_rows],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in Billed._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            # Setting up the df
            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            data, ts = add_header(trader=trader, process_identifier='BILLED', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'BILLED' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## EXPORT CSV
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)
            for entry in data:
                writer.writerow(entry)
            response['Content-Disposition'] = 'attachment; filename='+ s_filename

            return response


    return render(request, 'reconciliation/exportview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def export_hhraggr(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_hhraggr']

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = HHRAggr.objects.filter(
                id__in=[item[0] for item in s_rows],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in HHRAggr._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            # Setting up the df
            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            data, ts = add_header(trader=trader, process_identifier='HHRAGGR', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'HHRAGGR' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## EXPORT CSV
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)
            for entry in data:
                writer.writerow(entry)
            response['Content-Disposition'] = 'attachment; filename='+ s_filename

            return response


    return render(request, 'reconciliation/exportview.html', {"form": form})


# SEND VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def send_hhrvols(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get selected rows data as queryset
            s_rows = request.session['s_rows_hhrvols']

            dt_range = [[datetime.datetime.strptime(item[0],'%m/%Y'),
                        datetime.datetime.strptime(item[0],'%m/%Y') + pd.offsets.MonthEnd(0)] for item in s_rows]

            billing_month = max(d[0].month for d in dt_range)
            billing_year = max(d[0].year for d in dt_range)

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = HHRVols.objects.filter(
                poc__in=[item[1] for item in s_rows],
                network__in=[item[2] for item in s_rows],
                rec_type__in=[item[3] for item in s_rows],
                rec_participant__in=[item[4] for item in s_rows],
                profiles__in=[item[5] for item in s_rows],
                loss_category_code__in=[item[6] for item in s_rows],
                flow_direction__in=[item[7] for item in s_rows],
                dedicated_nsp__in=[item[8] for item in s_rows],
                )

            date_query = Q(date__range=dt_range[0])

            for t in dt_range[1:]:
                date_query |= Q(date__range=t)

            qs = qs.filter(date_query).order_by('date',)

            # Formatting of queryset into df

            all_fields = [f.name for f in HHRVols._meta.get_fields()]

            qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs_file), dtype=str)
            df.iloc[:,8] = pd.to_datetime(df.iloc[:,8])
            df.iloc[:,8] = df.iloc[:,8].dt.strftime('%d/%m/%Y')

            # Remove intervals 49/50 if all are NaN; prep for file upload
            cols = ['tp_quantity_49','tp_quantity_50']
            filtered_cols = df.loc[:, cols].dropna(axis=1).columns
            dropped_cols = [col for col in cols if col not in filtered_cols]
            new_cols = [col for col in df if col not in dropped_cols]
            df = df[new_cols]

            # Add header and set up filename structure
            data, ts = add_header(trader=trader, process_identifier='HHRVOLS', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'HHRVOLS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            result = alt_sftp_put(host=host_rm, user=user_rm, password=pw_rm, data=data, s_filename=s_filename)
            if result[s_filename][1].decode("utf-8")=='100%':
                qs.delete()     # Delete the selected file(s)
                messages.info(request, result)
            else:
                messages.error(request, result)
          
            form = HeaderForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/sendview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def send_icpdays(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_icpdays']

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = ICPDays.objects.filter(
                id__in=[item[0] for item in s_rows],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in ICPDays._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            # Setting up the df
            qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs_file), dtype=str)

            data, ts = add_header(trader=trader, process_identifier='ICPDAYS', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'ICPDAYS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## SEND CSV
            result = alt_sftp_put(host=host_rm, user=user_rm, password=pw_rm, data=data, s_filename=s_filename)
            
            if result[s_filename][1].decode("utf-8")=='100%':
                qs.delete()     # Delete the selected file(s)
                messages.info(request, result)
            else:
                messages.error(request, result)

            form = HeaderForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/sendview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def send_billed(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_billed']

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = Billed.objects.filter(
                id__in=[item[0] for item in s_rows],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in Billed._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            # Setting up the df
            qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs_file), dtype=str)

            data, ts = add_header(trader=trader, process_identifier='BILLED', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'BILLED' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## SEND CSV
            result = alt_sftp_put(host=host_rm, user=user_rm, password=pw_rm, data=data, s_filename=s_filename)
            
            if result[s_filename][1].decode("utf-8")=='100%':
                qs.delete()
                messages.info(request, result)
            else:
                messages.error(request, result)
            
            form = HeaderForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/sendview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def send_hhraggr(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':

        if form.is_valid():

            # Get data
            s_rows = request.session['s_rows_hhraggr']

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = HHRAggr.objects.filter(
                id__in=[item[0] for item in s_rows],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in HHRAggr._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            # Setting up the df
            qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs_file), dtype=str)

            data, ts = add_header(trader=trader, process_identifier='HHRAGGR', data=df, ref=str(ref))

            s_filename = trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'HHRAGGR' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            ## EXPORT CSV
            result = alt_sftp_put(host=host_rm, user=user_rm, password=pw_rm, data=data, s_filename=s_filename)
            
            if result[s_filename][1].decode("utf-8")=='100%':
                qs.delete()     # Delete the selected file(s)
                messages.info(request, result)
            else:
                messages.error(request, result)
            
            form = HeaderForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/sendview.html', {"form": form})



# CREATE VIEWS

@login_required
@allowed_users(allowed_roles=['admin'])
def create_hhrvols(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = s_hhrvols(billing_month=billing_month, billing_year=billing_year)
            tp = len(df.columns) + len(df.index.levels)
            cols = [f.name for f in HHRVols._meta.get_fields()][1:tp]
            cols.append(HHRVols._meta.get_fields()[-1].name)

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhrvols = HHRVolsResource()
            result = resource_hhrvols.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.error("Error", result.invalid_rows)

            else:
                result = resource_hhrvols.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)

            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def create_icpdays(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = s_icpdays(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in ICPDays._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_icpdays = ICPDaysResource()
            result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.error("Error", result.invalid_rows)

            else:
                result = resource_icpdays.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)

            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def create_billed(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():

            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = s_billed(billing_month=billing_month, billing_year=billing_year)

            cols = [f.name for f in Billed._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_billed = BilledResource()
            result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.error("Error", result.invalid_rows)

            else:
                result = resource_billed.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)

            form = BillingForm()

            return redirect('/reconciliation/')


    return render(request, 'reconciliation/createview.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def create_hhraggr(request):

    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = s_hhraggr(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in HHRAggr._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhraggr = HHRAggrResource()
            result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.error("Error", result.invalid_rows)

            else:
                result = resource_hhraggr.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)

            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})



# DELETE VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def delete_hhrvols(request):

    s_rows = request.session['s_rows_hhrvols']

    dt_range = [[datetime.datetime.strptime(item[0],'%m/%Y'),
                datetime.datetime.strptime(item[0],'%m/%Y') + pd.offsets.MonthEnd(0)] for item in s_rows]

    qs = HHRVols.objects.filter(
                poc__in=[item[1] for item in s_rows],
                network__in=[item[2] for item in s_rows],
                rec_type__in=[item[3] for item in s_rows],
                rec_participant__in=[item[4] for item in s_rows],
                profiles__in=[item[5] for item in s_rows],
                loss_category_code__in=[item[6] for item in s_rows],
                flow_direction__in=[item[7] for item in s_rows],
                dedicated_nsp__in=[item[8] for item in s_rows],
                )

    date_query = Q(date__range=dt_range[0])

    for t in dt_range[1:]:
        date_query |= Q(date__range=t)

    qs = qs.filter(date_query).order_by('date',)

    if request.method == 'POST':

        qs.delete()

        return redirect('/reconciliation/')

    context = {
        's_rows':s_rows,
        }

    return render(request, 'reconciliation/deleteview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def delete_icpdays(request, pk):
    
    rec_object = ICPDays.objects.get(id=pk)

    if request.method == "POST":
        rec_object.delete()
        return redirect('/reconciliation/')

    context = {
        's_rows':rec_object,
        }

    return render(request, 'reconciliation/deleteview.html', context)


@login_required
@allowed_users(allowed_roles=['admin'])
def delete_billed(request, pk):
    
    rec_object = Billed.objects.get(id=pk)

    if request.method == "POST":
        rec_object.delete()
        return redirect('/reconciliation/')

    context = {
        's_rows':rec_object,
        }

    return render(request, 'reconciliation/deleteview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def delete_hhraggr(request, pk):
    
    rec_object = HHRAggr.objects.get(id=pk)

    if request.method == "POST":
        rec_object.delete()
        return redirect('/reconciliation/')

    context = {
        's_rows':rec_object,
        }

    return render(request, 'reconciliation/deleteview.html', context)