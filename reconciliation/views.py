from django.shortcuts import render, redirect
import utils.reconciliation
import utils.credentials
from django import forms
import pandas as pd
import datetime, calendar

import reconciliation.resource
from tablib import Dataset
import reconciliation.models

from django.contrib.auth.decorators import login_required

YEAR_CHOICES = [(r, r) for r in range(2018, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class HeaderForm(forms.Form):
    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

class BillingForm(forms.Form):
    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)

@login_required
def index(request):
    form = HeaderForm(request.POST)

    if request.method=='POST':
        if form.is_valid() and ('hhrvols' in request.POST):
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))
            ref = cd.get('comment')

            qs = reconciliation.models.HHRVols.objects.filter(date__year=billing_year, date__month=billing_month)
            all_fields = [f.name for f in reconciliation.models.HHRVols._meta.get_fields()]

            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            df.dropna(axis=1, inplace=True)         # removes intervals 49/50 if not required / check if RM requires this

            data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='HHRVOLS', data=df, ref=str(ref))

            s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'HHRVOLS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            utils.reconciliation.upload(data, s_filename, sftp_dir='toreg')

            form = HeaderForm()

        if form.is_valid() and ('icpdays' in request.POST):
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))
            ref = cd.get('comment')

            qs = reconciliation.models.ICPDays.objects.filter(consumption_period=(str(billing_month).zfill(2) + '/' + str(billing_year)))
            all_fields = [f.name for f in reconciliation.models.ICPDays._meta.get_fields()]

            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='ICPDAYS', data=df, ref=str(ref))

            s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'ICPDAYS' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            utils.reconciliation.upload(data, s_filename, sftp_dir='toreg')

            form = HeaderForm()

        if form.is_valid() and ('billed' in request.POST):
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))
            ref = cd.get('comment')

            qs = reconciliation.models.Billed.objects.filter(consumption_period=(str(billing_month).zfill(2) + '/' + str(billing_year)))
            all_fields = [f.name for f in reconciliation.models.Billed._meta.get_fields()]

            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='BILLED', data=df, ref=str(ref))

            s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'BILLED' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            utils.reconciliation.upload(data, s_filename, sftp_dir='toreg')

            form = HeaderForm()

        if form.is_valid() and ('hhraggr' in request.POST):
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))
            ref = cd.get('comment')

            qs = reconciliation.models.HHRAggr.objects.filter(consumption_period=(str(billing_month).zfill(2) + '/' + str(billing_year)))
            all_fields = [f.name for f in reconciliation.models.HHRAggr._meta.get_fields()]

            qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
            df = pd.DataFrame(list(qs), dtype=str)

            data, ts = utils.reconciliation.add_header(trader=utils.credentials.trader, process_identifier='HHRAGGR', data=df, ref=str(ref))

            s_filename = utils.credentials.trader + '_' + 'E' + '_' + \
                'NZRM' + '_' + 'HHRAGGR' + '_' + str(billing_year) + str(billing_month).zfill(2) + '_' \
                    + ts.strftime('%Y%m%d') + '_' + ts.strftime('%H%M') + '.csv'

            utils.reconciliation.upload(data, s_filename, sftp_dir='toreg')

            form = HeaderForm()

    return render(request, 'reconciliation/home.html', {"form":form})



@login_required
def hhrvols(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_hhrvols(billing_month=billing_month, billing_year=billing_year)
            tp = len(df.columns) + len(df.index.levels)
            cols = [f.name for f in reconciliation.models.HHRVols._meta.get_fields()][1:tp]
            cols.append(reconciliation.models.HHRVols._meta.get_fields()[-1].name)

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhrvols = reconciliation.resource.HHRVolsResource()
            result = resource_hhrvols.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_hhrvols.import_data(data, dry_run=False, use_transactions=True)

            form = BillingForm()

    return render(request, 'reconciliation/index.html', {"form": form})

@login_required
def icpdays(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_icpdays(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in reconciliation.models.ICPDays._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_icpdays = reconciliation.resource.ICPDaysResource()
            result = resource_icpdays.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_icpdays.import_data(data, dry_run=False, use_transactions=True)
            
            form = BillingForm()

    return render(request, 'reconciliation/index.html', {"form": form})

@login_required
def billed(request):
    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_billed(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in reconciliation.models.Billed._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_billed = reconciliation.resource.BilledResource()
            result = resource_billed.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_billed.import_data(data, dry_run=False, use_transactions=True)
            
            form = BillingForm()

    return render(request, 'reconciliation/index.html', {"form": form})

@login_required
def hhraggr(request):

    form = BillingForm(request.POST)

    if request.method=='POST':
        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('month'))
            billing_year = int(cd.get('year'))

            df = utils.reconciliation.s_hhraggr(billing_month=billing_month, billing_year=billing_year)
            cols = [f.name for f in reconciliation.models.HHRAggr._meta.get_fields()][1:]

            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            resource_hhraggr = reconciliation.resource.HHRAggrResource()
            result = resource_hhraggr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = resource_hhraggr.import_data(data, dry_run=False, use_transactions=True)
            
            form = BillingForm()
            
    return render(request, 'reconciliation/index.html', {"form": form})