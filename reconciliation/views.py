from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import F, Q, Sum
from django.db.models.functions import TruncMonth
from django import forms

import utils.reconciliation
import utils.credentials

import pandas as pd
from tablib import Dataset
import datetime, calendar
import csv

from reconciliation.models import *
from reconciliation.resource import *


# Forms
YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class HeaderForm(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

class BillingForm(forms.Form):
    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)


# Main reconciliation home page
@login_required
def home(request):

    # HHRVOLS TABLE
    trading_intervals = ['tp_quantity_' + str(i) for i in range(1,51)]
    fields = ['date_label']
    fields.extend([f.name for f in HHRVols._meta.get_fields()][1:9])

    hhrvols_object = HHRVols.objects.all().order_by('-date')
    hhrvols_object = hhrvols_object.annotate(
        total_value = sum([F(t) for t in trading_intervals])
        ).annotate(
            date_label=TruncMonth('date')
        ).values(
            *fields,
        ).annotate(
            total=Sum('total_value'),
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
        
        if form.is_valid() and (('export_hhrvols' in request.POST) or ('delete_hhrvols' in request.POST) or ('upload_hhrvols' in request.POST)):

            tosave = request.POST.getlist('selected_options')
            tosave = [tosave[i].split() for i, value in enumerate(tosave,0)]

            dt_range = [[datetime.datetime.strptime(item[0],'%m/%Y'),
                        datetime.datetime.strptime(item[0],'%m/%Y') + pd.offsets.MonthEnd(0)] for item in tosave]

            billing_month = max(d[0].month for d in dt_range)
            billing_year = max(d[0].year for d in dt_range)

            cd = form.cleaned_data
            ref = cd.get('comment')
            
            qs = HHRVols.objects.filter(
                poc__in=[item[1] for item in tosave],
                network__in=[item[2] for item in tosave],
                rec_type__in=[item[3] for item in tosave],
                rec_participant__in=[item[4] for item in tosave],
                profiles__in=[item[5] for item in tosave],
                loss_category_code__in=[item[6] for item in tosave],
                flow_direction__in=[item[7] for item in tosave],
                dedicated_nsp__in=[item[8] for item in tosave],
                )
            
            date_query = Q(date__range=dt_range[0])

            for t in dt_range[1:]:
                date_query |= Q(date__range=t)

            qs = qs.filter(date_query).order_by('date',)

            all_fields = [f.name for f in HHRVols._meta.get_fields()]

            if 'export_hhrvols' in request.POST:
                
                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                filename = "ExportFile" + "_" + str(billing_year) + str(billing_month).zfill(2)

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'HHRVOLS' + '.csv'

                return response

            if 'upload_hhrvols' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                # removes intervals 49/50 if all NaN
                cols = ['tp_quantity_49','tp_quantity_50']
                filtered_cols = df.loc[:, cols].dropna(axis=1).columns
                dropped_cols = [col for col in cols if col not in filtered_cols]
                new_cols = [col for col in df if col not in dropped_cols]
                df = df[new_cols]
                # # # #
                data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='HHRVOLS', data=df, ref=str(ref))

                s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                    'NZRM' + '_' + 'HHRVOLS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                        + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

                utils.reconciliation.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_reconciliation,
                    user=utils.credentials.user_reconciliation,
                    pw=utils.credentials.pw_reconciliation,
                    port=utils.credentials.port_reconciliation,
                    sftp_dir='toreg'
                    )

                form = HeaderForm()

            if 'delete_hhrvols' in request.POST:

                qs.delete()
                return redirect('/reconciliation/')

        if form.is_valid() and (('export_icpdays' in request.POST) or ('upload_icpdays' in request.POST)):
            
            tosave = request.POST.getlist('selected_options')
            tosave = [tosave[i].split() for i, value in enumerate(tosave,0)]

            cd = form.cleaned_data
            ref = cd.get('comment')
            
            qs = ICPDays.objects.filter(
                id__in=[item[0] for item in tosave],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in ICPDays._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year


            if 'export_icpdays' in request.POST:
                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                filename = "ExportFile" + "_" + str(billing_year) + str(billing_month).zfill(2)

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'ICPDAYS' + '.csv'

                return response

            if 'upload_icpdays' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='ICPDAYS', data=df, ref=str(ref))

                s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                    'NZRM' + '_' + 'ICPDAYS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                        + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

                utils.reconciliation.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_reconciliation,
                    user=utils.credentials.user_reconciliation,
                    pw=utils.credentials.pw_reconciliation,
                    port=utils.credentials.port_reconciliation,
                    sftp_dir='toreg'
                    )

                form = HeaderForm()

        if form.is_valid() and (('export_billed' in request.POST) or ('upload_billed' in request.POST)):

            tosave = request.POST.getlist('selected_options')
            tosave = [tosave[i].split() for i, value in enumerate(tosave,0)]

            cd = form.cleaned_data
            ref = cd.get('comment')
            
            qs = Billed.objects.filter(
                id__in=[item[0] for item in tosave],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in Billed._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            if 'export_billed' in request.POST:
                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                filename = "ExportFile" + "_" + str(billing_year) + str(billing_month).zfill(2)

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'BILLED' + '.csv'

                return response

            if 'upload_billed' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='BILLED', data=df, ref=str(ref))

                s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                    'NZRM' + '_' + 'BILLED' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                        + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

                utils.reconciliation.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_reconciliation,
                    user=utils.credentials.user_reconciliation,
                    pw=utils.credentials.pw_reconciliation,
                    port=utils.credentials.port_reconciliation,
                    sftp_dir='toreg'
                )

                form = HeaderForm()

        if form.is_valid() and (('export_hhraggr' in request.POST) or ('upload_hhraggr' in request.POST)):

            tosave = request.POST.getlist('selected_options')
            tosave = [tosave[i].split() for i, value in enumerate(tosave,0)]

            cd = form.cleaned_data
            ref = cd.get('comment')
            
            qs = HHRAggr.objects.filter(
                id__in=[item[0] for item in tosave],
                )

            qs = qs.order_by('consumption_period',)

            all_fields = [f.name for f in HHRAggr._meta.get_fields()]
            billing_month = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).month
            billing_year = max([datetime.datetime.strptime(item.consumption_period,'%m/%Y') for item in qs]).year

            if 'export_hhraggr' in request.POST:
                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                filename = "ExportFile" + "_" + str(billing_year) + str(billing_month).zfill(2)

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'HHRAGGR' + '.csv'

                return response

            if 'upload_hhraggr' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='HHRAGGR', data=df, ref=str(ref))

                s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                    'NZRM' + '_' + 'HHRAGGR' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                        + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

                utils.reconciliation.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_reconciliation,
                    user=utils.credentials.user_reconciliation,
                    pw=utils.credentials.pw_reconciliation,
                    port=utils.credentials.port_reconciliation,
                    sftp_dir='toreg'
                )

                form = HeaderForm()

    context={
        'form':form,
        'hhrvols_object':hhrvols_object,
        'icpdays_object':icpdays_object,
        'billed_object':billed_object,
        'hhraggr_object':hhraggr_object,
    }


    return render(request, 'reconciliation/home.html', context)

# Create views

@login_required
def create_hhrvols(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_hhrvols(billing_month=billing_month, billing_year=billing_year)
            tp = len(df.columns) + len(df.index.levels)
            cols = [f.name for f in HHRVols._meta.get_fields()][1:tp]
            cols.append(HHRVols._meta.get_fields()[-1].name)

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhrvols = HHRVolsResource()
            result = resource_hhrvols.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_hhrvols.import_data(data, dry_run=False, use_transactions=True)

            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})

@login_required
def create_icpdays(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_icpdays(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in ICPDays._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_icpdays = ICPDaysResource()
            result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_icpdays.import_data(data, dry_run=False, use_transactions=True)
            
            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})

@login_required
def create_billed(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_billed(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in Billed._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_billed = BilledResource()
            result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_billed.import_data(data, dry_run=False, use_transactions=True)
            
            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})

@login_required
def create_hhraggr(request):

    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_hhraggr(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in HHRAggr._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhraggr = HHRAggrResource()
            result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_hhraggr.import_data(data, dry_run=False, use_transactions=True)
            
            form = BillingForm()

            return redirect('/reconciliation/')

    return render(request, 'reconciliation/createview.html', {"form": form})

# Delete views

@login_required
def delete_icpdays(request, pk):
    url_name = 'delete_icpdays'    
    rec_object = ICPDays.objects.get(id=pk)

    if request.method == "POST":
        rec_object.delete()
        return redirect('/reconciliation/')
    
    context = {
        'rec_object':rec_object,
        'url_name':url_name,}

    return render(request, 'reconciliation/deleteview.html', context)


@login_required
def delete_billed(request, pk):
    url_name = 'delete_billed'    
    rec_object = Billed.objects.get(id=pk)

    if request.method == "POST":
        rec_object.delete()
        return redirect('/reconciliation/')
    
    context = {
        'rec_object':rec_object,
        'url_name':url_name,}

    return render(request, 'reconciliation/deleteview.html', context)


@login_required
def delete_hhraggr(request, pk):
    url_name = 'delete_hhraggr'    
    rec_object = HHRAggr.objects.get(id=pk)

    if request.method == "POST":
        rec_object.delete()
        return redirect('/reconciliation/')
    
    context = {
        'rec_object':rec_object,
        'url_name':url_name,}

    return render(request, 'reconciliation/deleteview.html', context)