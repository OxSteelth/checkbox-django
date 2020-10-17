from django.db.models.fields import DateField

from .forms import *
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from datetime import datetime
from utils import *
from django.http import HttpResponse
import csv
from network.resource import *
from customers.resource import *
from utils.network import *
from utils.credentials import *

from tablib import Dataset


# Create your views here.
@login_required
def home(request):

    # Delete this afterwards
    # if request.method=='POST':
    #     if 'update_network_prices' in request.POST:

    #         df = pd.read_csv(r'C:\Users\sinma\Desktop\price_component_codes.csv', header=None)
    #         print(df)
    #         cols = [f.name for f in NetworkPricingComponent._meta.get_fields()][1:]
    #         print(cols)
    #         data = Dataset(headers=cols)
    #         data.extend(df.to_records(index=False))
    #         resource_obj = NetworkPricingComponentResource()
    #         result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

    #         errors = [result.has_validation_errors(), result.has_errors()]
    #         if any(errors):
    #             print("Error", errors.invalid_rows)

    #         else:
    #             result = resource_obj.import_data(data, dry_run=False, use_transactions=True)

    #######################

    # EIEP1 DATABASE TABLE
    fields = ['report_month', 'network_participant', 'poc', 'customer_no']
    eiep_obj = EIEP1.objects.all().order_by('-report_month')

    eiep_obj = eiep_obj.values(
            *fields,
        ).annotate(
            total_network_charge=Sum('network_charge'),
        ).order_by(
            *fields,
        )

    if request.method=='POST':
        
        s_rows = request.POST.getlist('selected_options')
        s_rows = [s_rows[i].split() for i, value in enumerate(s_rows,0)]

        request.session['s_rows'] = s_rows

        if 'delete_eiep1' in request.POST:

            if 's_rows' in request.session and request.session['s_rows']!=[]:
                s_rows = request.session['s_rows']
                messages.info(request, [s for s in s_rows])
                return redirect('/network/delete_eiep1/')

            elif 's_rows' not in request.session or request.session['s_rows']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')
            
            return redirect('/network/')

        if 'send_eiep1' in request.POST:

            if 's_rows' in request.session and request.session['s_rows']!=[]:
                s_rows = request.session['s_rows']
                messages.info(request, [s for s in s_rows])
                return redirect('/network/send_eiep1/')

            elif 's_rows' not in request.session or request.session['s_rows']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')

        if 'export_eiep1' in request.POST:

            if 's_rows' in request.session and request.session['s_rows']!=[]:
                s_rows = request.session['s_rows']
                messages.info(request, [s for s in s_rows])
                return redirect('/network/export_eiep1/')

            elif 's_rows' not in request.session or request.session['s_rows']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')

    context = {
        'eiep_obj':eiep_obj,
    }
    
    return render(request, 'network/home.html', context)



@login_required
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
            EIEP1_Resource = EIEP1Resource()
            result = EIEP1_Resource.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

            errors = [result.has_validation_errors(), result.has_errors()]
            if any(errors):
                print("Error", errors.invalid_rows)
                messages.warning(request, errors.invalid_rows)

            else:
                result = EIEP1_Resource.import_data(data, dry_run=False, use_transactions=True)
                print(result.totals)
                messages.success(request, result.totals)


            return redirect('/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form":form
    }

    return render(request, 'network/createview.html', context)


@login_required
def export_eiep1(request):

    if request.method == 'POST':
        form = HeaderForm(request.POST)

        if form.is_valid():

            ts = datetime.now()

            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)
            
            instance = form.save(commit=False)          
            s_rows = request.session['s_rows']

            qs = EIEP1.objects.filter(
                            report_month__in=[item[0] for item in s_rows],
                            network_participant__in=[item[1] for item in s_rows],
                            poc__in=[item[2] for item in s_rows],
                            customer_no__in=[item[3] for item in s_rows],
                            )

            # Header record
            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = '_'.join(list(set([item[1] for item in s_rows])))
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + 'T' + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))
            report_period_start = min(qs.values_list('start_date', flat=True)).strftime("%d/%m/%Y")
            report_period_end = min(qs.values_list('end_date', flat=True)).strftime("%d/%m/%Y")
            report_month = '_'.join(list(set([item[0] for item in s_rows])))
            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            # Retrieve fields in order of intended output
            all_fields = [
                [f.name for f in EIEP1._meta.get_fields()][1],
                'icp_identifier__icp_identifier']
            all_fields += [f.name for f in EIEP1._meta.get_fields()][3:]
            qs.order_by('-report_month',)

            # create csv header row
            hdr = ['HDR',
                file_type, eiep_version, sender, sent_on_behalf, recipient_participant,
                report_run_date_hdr, report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                report_month, utility_type, file_status
                ]
            writer.writerow(hdr)

            # write rows
            qs = qs.values_list(*all_fields)        # or .values() which will include headers

            # tidying up date and meter_read_status columns 
            df = pd.DataFrame(list(qs), dtype=str)

            for i in range(2,4):
                df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                df.iloc[:,i] = df.iloc[:,i].dt.strftime('%d/%m/%Y')

            meter_read_values = [['A', 'RD'], ['E', 'ES']]
            for i, j in meter_read_values:
                df.loc[df.iloc[:,7] == i, df.columns[7]] = j

            for entry in df.values.tolist():
                writer.writerow(entry)

            # Constructing filename
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            response['Content-Disposition'] = 'attachment; filename='+ s_filename
            
            return response

    form = HeaderForm()

    context = {
        "form":form
    }

    return render(request, 'network/exportview.html', context)


@login_required
def send_eiep1(request):

    if request.method == 'POST':
        form = HeaderForm(request.POST)

        if form.is_valid():

            ts = datetime.now()

            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)
            
            instance = form.save(commit=False)          
            s_rows = request.session['s_rows']

            qs = EIEP1.objects.filter(
                            report_month__in=[item[0] for item in s_rows],
                            network_participant__in=[item[1] for item in s_rows],
                            poc__in=[item[2] for item in s_rows],
                            customer_no__in=[item[3] for item in s_rows],
                            )

            # Header record
            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = '_'.join(list(set([item[1] for item in s_rows])))
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + 'T' + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))
            report_period_start = min(qs.values_list('start_date', flat=True)).strftime("%d/%m/%Y")
            report_period_end = min(qs.values_list('end_date', flat=True)).strftime("%d/%m/%Y")
            report_month = '_'.join(list(set([item[0] for item in s_rows])))
            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            # Retrieve fields in order of intended output
            all_fields = [
                [f.name for f in EIEP1._meta.get_fields()][1],
                'icp_identifier__icp_identifier']
            all_fields += [f.name for f in EIEP1._meta.get_fields()][3:]
            qs.order_by('-report_month',)

            # write rows
            qs = qs.values_list(*all_fields)

            # tidying up date and meter_read_status columns 
            df = pd.DataFrame(list(qs), dtype=str)

            for i in range(2,4):
                df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                df.iloc[:,i] = df.iloc[:,i].dt.strftime('%d/%m/%Y')

            meter_read_values = [['A', 'RD'], ['E', 'ES']]
            for i, j in meter_read_values:
                df.loc[df.iloc[:,7] == i, df.columns[7]] = j

            data = df.values.tolist()

            # create csv header row
            hdr = ['HDR',
                file_type, eiep_version, sender, sent_on_behalf, recipient_participant,
                report_run_date_hdr, report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                report_month, utility_type, file_status
                ]
            data.insert(0, hdr)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            upload(data=data,
                    s_filename=s_filename,
                    host=host_registry,
                    user=user_registry,
                    pw=pw_registry,
                    port=port_registry,
                    sftp_dir='EIEPout'
                    )

            return redirect('/network/')

    form = HeaderForm()

    context = {
        "form":form
    }

    return render(request, 'network/sendview.html', context)


@login_required
def delete_eiep1(request):

    s_rows = request.session['s_rows']

    if request.method == 'POST':

        if 'confirm' in request.POST:

            qs = EIEP1.objects.filter(
                            report_month__in=[item[0] for item in s_rows],
                            network_participant__in=[item[1] for item in s_rows],
                            poc__in=[item[2] for item in s_rows],
                            customer_no__in=[item[3] for item in s_rows],
                            )

            qs.delete()

            return redirect('/network/')

    context = {
        "s_rows":s_rows
    }

    return render(request, 'network/deleteview.html', context)