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

# CREATE VIEWS

@login_required
@allowed_users(allowed_roles=['admin'])
def create_hhrvols(request):
    form = BillingForm(request.POST)

    if 'apply' in request.POST:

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

            return redirect('/admin/reconciliation/')

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create HHRVOLS submission file",
    }

    return render(request, 'admin/confirm.html', context)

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

            return redirect('/admin/reconciliation/')

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create ICPDAYS submission file",
    }

    return render(request, 'admin/confirm.html', context)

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

            return redirect('/admin/reconciliation/')

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create BILLED submission file",
    }

    return render(request, 'admin/confirm.html', context)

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

            return redirect('/admin/reconciliation/')

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create HHRAGGR submission file",
    }

    return render(request, 'admin/confirm.html', context)