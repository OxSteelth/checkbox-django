from .forms import *
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from django.contrib import messages
from datetime import datetime
from datetime import date
from utils import *
from tablib import Dataset

from network.resource import *
from utils.resource import *

from utils.inputs.network import *
from utils.inputs.credentials import *

@login_required
@allowed_users(allowed_roles=['admin'])
def create_eiep1(request):

    if request.method == 'POST':
        form = BillingForm(request.POST)

        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('billing_month'))
            billing_year = int(cd.get('billing_year'))
            recipient_participant = cd.get('recipient_participant')
           
            df = s_eiep1(billing_month=billing_month, billing_year=billing_year, network=recipient_participant)

            # Upload to database
            cols = [f.name for f in EIEP1._meta.get_fields()][1:]
            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            eiepResource = EIEP1Resource()
            result = eiepResource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.warning(request, result.invalid_rows)

            else:
                result = eiepResource.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)


            return redirect('/admin/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create EIEP1 Detailed Billing & Volume Information submission file",
    }

    return render(request, 'admin/confirm.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def create_eiep3(request):

    if request.method == 'POST':
        form = BillingForm(request.POST)

        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('billing_month'))
            billing_year = int(cd.get('billing_year'))
            recipient_participant = cd.get('recipient_participant')
           
            df = s_eiep3(billing_month=billing_month, billing_year=billing_year, network=recipient_participant)
        
            # Upload to database
            cols = [f.name for f in EIEP3._meta.get_fields()][1:]
            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            eiepResource = EIEP3Resource()
            result = eiepResource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.warning(request, result.invalid_rows)

            else:
                result = eiepResource.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)

            return redirect('/admin/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create EIEP3 HH Metering Information submission file",
    }

    return render(request, 'admin/confirm.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def create_eiep4(request):

    if request.method == 'POST':
        form = BillingForm(request.POST)

        if form.is_valid():
            cd = form.cleaned_data
            billing_month = int(cd.get('billing_month'))
            billing_year = int(cd.get('billing_year'))
            recipient_participant = cd.get('recipient_participant')
            file_status = cd.get('file_status')
            df = s_eiep4(billing_month=billing_month, billing_year=billing_year, network=recipient_participant, file_status=file_status)
            # Upload to database
            cols = [f.name for f in EIEP4._meta.get_fields()][1:]
            data = Dataset(headers=cols)
            data.extend(df.to_records(index=False))
            eiepResource = EIEP4Resource()
            result = eiepResource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                messages.warning(request, result.invalid_rows)

            else:
                result = eiepResource.import_data(data, dry_run=False, use_transactions=True)
                messages.success(request, result.totals)

            return redirect('/admin/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form": form,
        "action_name": "create",
        "button_text": "Create Now",
        "title":"Create EIEP4 Customer Information submission file",
    }

    return render(request, 'admin/confirm.html', context)
