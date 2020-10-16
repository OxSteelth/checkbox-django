from .forms import *
from django.shortcuts import render, redirect
from django.db.models import Sum
from datetime import datetime
import utils.credentials
from network.resource import *
from utils.network import *

from django.http import HttpResponse
from tablib import Dataset


# Create your views here.
def home(request):

    fields = [f.name for f in EIEP1._meta.get_fields()]
    eiep_obj = EIEP1.objects.all().order_by('-report_month')

    eiep_obj = eiep_obj.values(
            *fields,
        ).annotate(
            total_network_charge=Sum('network_charge'),
        ).order_by(
            *fields,
        )





    context = {
        'eiep_obj':eiep_obj,
    }
    
    return render(request, 'network/home.html', context)


def create_eiep1(request):

    if request.method == 'POST':
        form = HeaderForm(request.POST)

        if form.is_valid():
            instance = form.save(commit=False)

            ts = datetime.now()

            # Header record
            instance.header_record_type = 'HDR'
            instance.sender = utils.credentials.trader
            instance.sent_on_behalf = utils.credentials.trader
            instance.utility_type = 'E'     # E, electricity
            instance.report_run_date = ts.strftime("%Y-%m-%d")
            instance.report_run_time = ts.strftime('%H:%M')
            instance.unique_file_id = ts.strftime("%Y%m%d") + 'T' + ts.strftime('%H%M%S')
          
            # Row records
            billing_year = int(instance.report_month[:4])
            billing_month = int(instance.report_month[4:])
           
            df = s_eiep1(billing_month=billing_month, billing_year=billing_year, network=instance.recipient_participant)

            # Remaining header records
            instance.records = len(df)
            instance.report_period_start_date = ts.strftime("%Y-%m-%d")
            instance.report_period_end_date = ts.strftime("%Y-%m-%d")

            # s_filename = utils.credentials.trader + 'E' + 
            # df.to_csv(r'C:\Users\sinma\Desktop\output.csv')

            instance.save()

            # Upload to database
            cols = [f.name for f in EIEP1._meta.get_fields()][1:]
            data = Dataset(headers=cols)
            data.extend(df.to_records(index=True))
            EIEP1_Resource = EIEP1Resource()
            result = EIEP1_Resource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)

            else:
                result = EIEP1_Resource.import_data(data, dry_run=False, use_transactions=True)
                print(result.totals)

            return redirect('/network/')

        else:
            print("Check input")


    form = HeaderForm()

    context = {
        "form":form
    }

    return render(request, 'network/form.html', context)

