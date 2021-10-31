from django.shortcuts import render, redirect
from django.contrib import messages

from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from reconciliation.tasks import raise_invoices
from customers.models import *
from customers.resource import *
from customers.forms import *
from utils.inputs.xerorequests import *


@login_required
@allowed_users(allowed_roles=['admin'])
def create_invoice(request):

    form = YearMonthForm()

    if 'apply' in request.POST:

        form = YearMonthForm(request.POST)

        if form.is_valid():

            cd = form.cleaned_data

            # Prepare invoice import file
            cd = form.cleaned_data
            b_month = int(cd.get('month'))
            b_year = int(cd.get('year'))

            json_response = raise_invoices(month=b_month,year=b_year)

            if json_response['Status']=='OK':
                messages.add_message(request, messages.SUCCESS, "Successfully added {} records to billing".format(len(json_response['Invoices'])))
            else:
                messages.add_message(request, messages.ERROR, str(json_response['Status']))
                return redirect('/admin/customers/')

    context = {
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create New Invoices",
    }

    return render(request, 'admin/confirm.html', context)