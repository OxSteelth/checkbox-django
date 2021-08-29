from .forms import *
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from django.db.models.functions import TruncMonth
from django.contrib import messages
from django.db.models import Sum
from datetime import datetime
from datetime import date
from utils import *
from django.http import HttpResponse
import csv
from tablib import Dataset

from network.resource import *
from utils.resource import *

from utils.inputs.network import *
from utils.inputs.credentials import *

# INPUTS AND NOTIFICATIONS
@login_required
@allowed_users(allowed_roles=['admin'])
def deleteNetNotification(request, pk):
    
    notification_file = NetworkNotifications.objects.get(id=pk)

    if request.method == "POST":
        notification_file.delete()
        messages.info(request, 'Notification deleted')
        return redirect('/network/')
    
    context = {
        's_rows':notification_file,
        }

    return render(request, 'network/deleteview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updateNetNotification(request, pk):

    notification_file = NetworkNotifications.objects.get(id=pk)
    form = NetworkNotificationsForm(instance=notification_file)

    if request.method == 'POST':
        form = NetworkNotificationsForm(request.POST, instance=notification_file)

        if form.is_valid():

            form.save()
            return redirect('/network/')

    context = {"form": form}

    return render(request, 'network/form.html', context)


# DASHBOARD VIEW
@login_required
@allowed_users(allowed_roles=['admin'])
def home(request):

    # Network notifications
    notifications_object = NetworkNotifications.objects.all().order_by('-date_received')

    # EIEP1 DATABASE TABLE
    fields = ['report_month', 'network_participant', 'poc', 'customer_no']
    eiep1_obj = EIEP1.objects.all().order_by('-report_month')
    eiep1_obj = eiep1_obj.values(
            *fields,
        ).annotate(
            total_network_charge=Sum('network_charge'),
        ).order_by(
            *fields,
        )

    fields = ['date_label', 'energy_flow_direction', 'icp_identifier__customer_no' , 'icp_identifier__price_category_code__network']
    eiep3_obj = EIEP3.objects.all().order_by('-date')
    eiep3_obj = eiep3_obj.annotate(
            date_label=TruncMonth('date'),
        ).values(
            *fields,
        ).annotate(
            active_energy=Sum('active_energy'),
            reactive_energy=Sum('reactive_energy'),
            apparent_energy=Sum('apparent_energy'),
        ).order_by(
            *fields,
        )

    eiep4_obj = EIEP4.objects.all().order_by('-event_date')

    # POST METHODS
    if request.method=='POST':
        
        s_rows_eiep1 = request.POST.getlist('s_rows_eiep1')
        s_rows_eiep1 = [s_rows_eiep1[i].split() for i, value in enumerate(s_rows_eiep1,0)]

        s_rows_eiep3 = request.POST.getlist('s_rows_eiep3')
        s_rows_eiep3 = [s_rows_eiep3[i].split() for i, value in enumerate(s_rows_eiep3,0)]

        request.session['s_rows_eiep1'] = s_rows_eiep1
        request.session['s_rows_eiep3'] = s_rows_eiep3

        if 'delete_eiep1' in request.POST:

            if 's_rows_eiep1' in request.session and request.session['s_rows_eiep1']!=[]:
                s_rows_eiep1 = request.session['s_rows_eiep1']
                messages.info(request, [s for s in s_rows_eiep1])
                return redirect('/network/delete_eiep1/')

            elif 's_rows_eiep1' not in request.session or request.session['s_rows_eiep1']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')
            
            return redirect('/network/')

        if 'delete_eiep3' in request.POST:

            if 's_rows_eiep3' in request.session and request.session['s_rows_eiep3']!=[]:
                s_rows_eiep3 = request.session['s_rows_eiep3']
                messages.info(request, [s for s in s_rows_eiep3])
                return redirect('/network/delete_eiep3/')

            elif 's_rows_eiep3' not in request.session or request.session['s_rows_eiep3']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')
            
            return redirect('/network/')

        if 'send_eiep1' in request.POST:

            if 's_rows_eiep1' in request.session and request.session['s_rows_eiep1']!=[]:
                s_rows_eiep1 = request.session['s_rows_eiep1']
                messages.info(request, [s for s in s_rows_eiep1])
                return redirect('/network/send_eiep1/')

            elif 's_rows_eiep1' not in request.session or request.session['s_rows_eiep1']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')

        if 'send_eiep3' in request.POST:

            if 's_rows_eiep3' in request.session and request.session['s_rows_eiep3']!=[]:
                s_rows_eiep3 = request.session['s_rows_eiep3']
                messages.info(request, [s for s in s_rows_eiep3])
                return redirect('/network/send_eiep3/')

            elif 's_rows_eiep3' not in request.session or request.session['s_rows_eiep3']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')

        if 'send_eiep4' in request.POST:
            return redirect('/network/send_eiep4/')


        if 'export_eiep1' in request.POST:

            if 's_rows_eiep1' in request.session and request.session['s_rows_eiep1']!=[]:
                s_rows_eiep1 = request.session['s_rows_eiep1']
                messages.info(request, [s for s in s_rows_eiep1])
                return redirect('/network/export_eiep1/')

            elif 's_rows_eiep1' not in request.session or request.session['s_rows_eiep1']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')

        if 'export_eiep3' in request.POST:

            if 's_rows_eiep3' in request.session and request.session['s_rows_eiep3']!=[]:
                s_rows_eiep3 = request.session['s_rows_eiep3']
                messages.info(request, [s for s in s_rows_eiep3])
                return redirect('/network/export_eiep3/')

            elif 's_rows_eiep3' not in request.session or request.session['s_rows_eiep3']==[]:
                messages.warning(request,'No session data')
                return redirect('/network/')

        if 'export_eiep4' in request.POST:
            return redirect('/network/export_eiep4/')


    context = {
        'notifications_object': notifications_object,
        'eiep1_obj':eiep1_obj,
        'eiep3_obj':eiep3_obj,
        'eiep4_obj':eiep4_obj,
    }
    
    return render(request, 'network/home.html', context)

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


            return redirect('/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form":form
    }

    return render(request, 'network/createview.html', context)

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

            return redirect('/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form":form
    }

    return render(request, 'network/createview.html', context)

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
           
            df = s_eiep4(billing_month=billing_month, billing_year=billing_year, network=recipient_participant)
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

            return redirect('/network/')

        else:
            print("Check input")


    form = BillingForm()

    context = {
        "form":form
    }

    return render(request, 'network/createview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_eiep1(request):

    if request.method == 'POST':
        form = HeaderRecordForm(request.POST)

        if form.is_valid():

            # Retrieving data
            instance = form.save(commit=False)
            s_rows = request.session['s_rows_eiep1']

            qs = EIEP1.objects.filter(
                            report_month__in=[item[0] for item in s_rows],
                            network_participant__in=[item[1] for item in s_rows],
                            poc__in=[item[2] for item in s_rows],
                            customer_no__in=[item[3] for item in s_rows],
                            )

            # Retrieve fields in order of intended output
            all_fields = [
                [f.name for f in EIEP1._meta.get_fields()][1],
                'icp_identifier__icp_identifier']
            all_fields += [f.name for f in EIEP1._meta.get_fields()][3:]
            qs.order_by('-report_month',)

            qs = qs.values_list(*all_fields)        # or .values() which will include headers
            df = pd.DataFrame(list(qs), dtype=str)

            # Formatting date and meter_read_status columns 
            for i in range(2,4):
                df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                df.iloc[:,i] = df.iloc[:,i].dt.strftime('%d/%m/%Y')

            # Header record
            ts = datetime.now()
            billing_cycle = list(qs.annotate(label=TruncMonth('start_date')).values_list('label', flat=True).distinct())[0]
            billing_month = billing_cycle.month
            billing_year = billing_cycle.year

            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = list(qs.values_list('icp_identifier__network',flat=True).distinct())[0]
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))
            report_period_start = min(qs.values_list('start_date', flat=True)).strftime("%d/%m/%Y")
            report_period_end = max(qs.values_list('end_date', flat=True)).strftime("%d/%m/%Y")
            report_month = str(billing_year) + str(billing_month).zfill(2)
            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            hdr = ['HDR',
                file_type, eiep_version, sender, sent_on_behalf, recipient_participant,
                report_run_date_hdr, report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                report_month, utility_type, file_status
                ]

            # Constructing file and upload/export CSV 
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)

            writer.writerow(hdr)

            for entry in df.values.tolist():
                writer.writerow(entry)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            response['Content-Disposition'] = 'attachment; filename='+ s_filename
            
            return response

    form = HeaderRecordForm(initial={'file_type': 'ICPMMRM', 'eiep_version': 11.1})

    context = {
        "form":form
    }

    return render(request, 'network/exportview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_eiep3(request):

    if request.method == 'POST':
        form = HeaderRecordForm(request.POST)

        if form.is_valid():

            # Retrieving data
            instance = form.save(commit=False)          
            s_rows = request.session['s_rows_eiep3']

            qs = EIEP3.objects.filter(
                            icp_identifier__price_category_code__network__in=[item[1] for item in s_rows],
                            icp_identifier__customer_no__in=[item[2] for item in s_rows],
                            energy_flow_direction__in=[item[3] for item in s_rows],
                            )

            dt_range = [[datetime.strptime(item[0],'%Y%m'),
                datetime.strptime(item[0],'%Y%m') + pd.offsets.MonthEnd(0)] for item in s_rows]
            
            date_query = Q(date__range=dt_range[0])

            for t in dt_range[1:]:
                date_query |= Q(date__range=t)

            qs = qs.filter(date_query)

            # Retrieve fields in order of intended output
            all_fields = [
                [f.name for f in EIEP3._meta.get_fields()][1],
                'icp_identifier__icp_identifier']
            all_fields += [f.name for f in EIEP3._meta.get_fields()][3:]
            qs.order_by('-date',)

            qs = qs.values_list(*all_fields)        # or .values() which will include headers
            df = pd.DataFrame(list(qs), dtype=str)

            # Formatting date and meter_read_status columns
            df.iloc[:,4] = pd.to_datetime(df.iloc[:,4])
            df.iloc[:,4] = df.iloc[:,4].dt.strftime('%d/%m/%Y')

            # Header record
            ts = datetime.now()
            billing_cycle = list(qs.annotate(label=TruncMonth('date')).values_list('label', flat=True).distinct())[0]
            billing_month = billing_cycle.month
            billing_year = billing_cycle.year

            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = list(qs.values_list('icp_identifier__network',flat=True).distinct())[0]
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))
            report_period_start = min(qs.values_list('date', flat=True)).strftime("%d/%m/%Y")
            report_period_end = max(qs.values_list('date', flat=True)).strftime("%d/%m/%Y")
            report_month = str(billing_year) + str(billing_month).zfill(2)
            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            hdr = ['HDR',file_type,eiep_version,sender,sent_on_behalf,recipient_participant,report_run_date_hdr,
                report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,report_month,
                utility_type, file_status]

            # Constructing file and upload/export CSV 
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)

            writer.writerow(hdr)

            for entry in df.values.tolist():
                writer.writerow(entry)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            response['Content-Disposition'] = 'attachment; filename='+ s_filename
            
            return response

    form = HeaderRecordForm(initial={'file_type': 'ICPHH', 'eiep_version': 11})

    context = {
        "form":form
    }

    return render(request, 'network/exportview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_eiep4(request):

    if request.method == 'POST':
        form = HeaderRecordForm(request.POST)

        if form.is_valid():

            # Retrieving data
            instance = form.save(commit=False)          

            qs = EIEP4.objects.all()

            # Retrieve fields in order of intended output
            all_fields = [f.name for f in EIEP4._meta.get_fields()][1:]
            all_fields = [a.replace('icp_identifier', 'icp_identifier__icp_identifier') for a in all_fields]
            qs.order_by('-event_date',)

            qs = qs.values_list(*all_fields)        # or .values() which will include headers
            df = pd.DataFrame(list(qs), dtype=str)

            # Formatting date and meter_read_status columns 
            for i in [-1,-9]:
                df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                df.iloc[:,i] = df.iloc[:,i].apply(lambda x: x.strftime('%d/%m/%Y') if pd.notnull(x) else '')

            # Header record
            ts = datetime.now()
            billing_cycle = list(qs.annotate(label=TruncMonth('event_date')).values_list('label', flat=True).distinct())[0]
            billing_month = billing_cycle.month
            billing_year = billing_cycle.year
            _, num_days = calendar.monthrange(billing_year, billing_month)

            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = list(qs.values_list('icp_identifier__network',flat=True).distinct())[0]
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))

            report_period_start = report_period_start = min(list(qs.values_list('event_date', flat=True).distinct())).strftime("%d/%m/%Y")
            report_period_end = max(list(qs.values_list('event_date', flat=True).distinct())).strftime("%d/%m/%Y")
            report_month = str(billing_year) + str(billing_month).zfill(2)

            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            hdr = ['HDR',file_type,eiep_version,sender,sent_on_behalf,recipient_participant,report_run_date_hdr,
                report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                utility_type, file_status]

            # Constructing file and upload/export CSV 
            response = HttpResponse(content_type='text/csv')
            writer = csv.writer(response)

            writer.writerow(hdr)

            for entry in df.values.tolist():
                writer.writerow(entry)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            response['Content-Disposition'] = 'attachment; filename='+ s_filename
            
            return response

    form = HeaderRecordForm(initial={'file_type': 'CUSIN', 'eiep_version': 11})

    context = {
        "form":form
    }

    return render(request, 'network/exportview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_eiep1(request):

    if request.method == 'POST':
        form = HeaderRecordForm(request.POST)

        if form.is_valid():
            
            # Retrieving data
            instance = form.save(commit=False)          
            s_rows = request.session['s_rows_eiep1']

            qs = EIEP1.objects.filter(
                            report_month__in=[item[0] for item in s_rows],
                            network_participant__in=[item[1] for item in s_rows],
                            poc__in=[item[2] for item in s_rows],
                            customer_no__in=[item[3] for item in s_rows],
                            )

            # Retrieve fields in order of intended output
            all_fields = [
                [f.name for f in EIEP1._meta.get_fields()][1],
                'icp_identifier__icp_identifier']
            all_fields += [f.name for f in EIEP1._meta.get_fields()][3:]
            qs.order_by('-report_month',)

            qs = qs.values_list(*all_fields)
            df = pd.DataFrame(list(qs), dtype=str)

            # Formatting date and meter_read_status columns 
            for i in range(2,4):
                df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                df.iloc[:,i] = df.iloc[:,i].dt.strftime('%d/%m/%Y')

            # Header record
            ts = datetime.now()

            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = '_'.join(list(set([item[1] for item in s_rows])))
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))
            report_period_start = min(qs.values_list('start_date', flat=True)).strftime("%d/%m/%Y")
            report_period_end = min(qs.values_list('end_date', flat=True)).strftime("%d/%m/%Y")
            report_month = '_'.join(list(set([item[0] for item in s_rows])))
            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            hdr = ['HDR',
                file_type, eiep_version, sender, sent_on_behalf, recipient_participant,
                report_run_date_hdr, report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                report_month, utility_type, file_status
                ]

            # Creating data object
            data = df.values.tolist()
            data.insert(0, hdr)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            # Send to SFTP
            upload(data=data,s_filename=s_filename,host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst,)
            messages.info(request, 'File sent to EIEP')

            return redirect('/network/')

    form = HeaderRecordForm(initial={'file_type': 'ICPMMRM', 'eiep_version': 11.1})

    context = {
        "form":form
    }

    return render(request, 'network/sendview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_eiep3(request):

    if request.method == 'POST':
        form = HeaderRecordForm(request.POST)

        if form.is_valid():
            
            # Retrieving data
            instance = form.save(commit=False)          
            s_rows = request.session['s_rows_eiep3']

            qs = EIEP3.objects.filter(
                            icp_identifier__price_category_code__network__in=[item[1] for item in s_rows],
                            icp_identifier__customer_no__in=[item[2] for item in s_rows],
                            energy_flow_direction__in=[item[3] for item in s_rows],
                            )

            dt_range = [[datetime.strptime(item[0],'%Y%m'),
                datetime.strptime(item[0],'%Y%m') + pd.offsets.MonthEnd(0)] for item in s_rows]
            
            date_query = Q(date__range=dt_range[0])

            for t in dt_range[1:]:
                date_query |= Q(date__range=t)

            qs = qs.filter(date_query)

            # Retrieve fields in order of intended output
            all_fields = [
                [f.name for f in EIEP3._meta.get_fields()][1],
                'icp_identifier__icp_identifier']
            all_fields += [f.name for f in EIEP3._meta.get_fields()][3:]
            qs.order_by('-date',)

            qs = qs.values_list(*all_fields)        # or .values() which will include headers
            df = pd.DataFrame(list(qs), dtype=str)

            # Formatting date and meter_read_status columns
            df.iloc[:,4] = pd.to_datetime(df.iloc[:,4])
            df.iloc[:,4] = df.iloc[:,4].dt.strftime('%d/%m/%Y')

            # Header record
            ts = datetime.now()

            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = '_'.join(list(set([item[1] for item in s_rows])))
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))
            report_period_start = min(qs.values_list('date', flat=True)).strftime("%d/%m/%Y")
            report_period_end = max(qs.values_list('date', flat=True)).strftime("%d/%m/%Y")
            report_month = list(set([item[0] for item in s_rows]))[0]
            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            hdr = ['HDR',
                file_type, eiep_version, sender, sent_on_behalf, recipient_participant,
                report_run_date_hdr, report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                report_month, utility_type, file_status
                ]

            # Creating data object
            data = df.values.tolist()
            data.insert(0, hdr)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            # Send to SFTP
            upload(data=data,s_filename=s_filename,host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst,)
            messages.info(request, 'File sent to EIEP')

            return redirect('/network/')

    form = HeaderRecordForm(initial={'file_type': 'ICPHH', 'eiep_version': 11})

    context = {
        "form":form
    }

    return render(request, 'network/sendview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_eiep4(request):

    if request.method == 'POST':
        form = HeaderRecordForm(request.POST)

        if form.is_valid():

            # Retrieving data
            instance = form.save(commit=False)          

            qs = EIEP4.objects.all()

            # Retrieve fields in order of intended output
            all_fields = [f.name for f in EIEP4._meta.get_fields()][1:]
            all_fields = [a.replace('icp_identifier', 'icp_identifier__icp_identifier') for a in all_fields]
            qs.order_by('-event_date',)

            qs = qs.values_list(*all_fields)        # or .values() which will include headers
            df = pd.DataFrame(list(qs), dtype=str)

            # Formatting date and meter_read_status columns 
            for i in [-1,-9]:
                df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                df.iloc[:,i] = df.iloc[:,i].apply(lambda x: x.strftime('%d/%m/%Y') if pd.notnull(x) else '')

            # Header record
            ts = datetime.now()
            billing_cycle = list(qs.annotate(label=TruncMonth('event_date')).values_list('label', flat=True).distinct())[0]
            billing_month = billing_cycle.month
            billing_year = billing_cycle.year
            _, num_days = calendar.monthrange(billing_year, billing_month)

            file_type = instance.file_type
            eiep_version = instance.eiep_version
            sender = trader
            sent_on_behalf = trader
            recipient_participant = list(qs.values_list('icp_identifier__network',flat=True).distinct())[0]
            report_run_date_hdr = ts.strftime("%d/%m/%Y")
            report_run_date_fn = ts.strftime("%Y%m%d")
            report_run_time = ts.strftime('%H:%M:%S')
            unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
            detail_records = len(qs.values_list('detail_record_type', flat=True))

            report_period_start = min(list(qs.values_list('event_date', flat=True).distinct())).strftime("%d/%m/%Y")
            report_period_end = max(list(qs.values_list('event_date', flat=True).distinct())).strftime("%d/%m/%Y")
            report_month = str(billing_year) + str(billing_month).zfill(2)

            utility_type = 'E'     # E, electricity
            file_status = instance.file_status

            hdr = ['HDR',file_type,eiep_version,sender,sent_on_behalf,recipient_participant,report_run_date_hdr,
                report_run_time, unique_file_id, detail_records, report_period_start, report_period_end,
                utility_type, file_status]

            # Creating data object
            data = df.values.tolist()
            data.insert(0, hdr)

            # Constructing filename and upload
            s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

            # Send to SFTP
            upload(data=data,s_filename=s_filename,host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst,)
            messages.info(request, 'File sent to EIEP')

            return redirect('/network/')

    form = HeaderRecordForm(initial={'file_type': 'CUSIN', 'eiep_version': 11})

    context = {
        "form":form
    }

    return render(request, 'network/sendview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def delete_eiep1(request):

    s_rows = request.session['s_rows_eiep1']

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

@login_required
@allowed_users(allowed_roles=['admin'])
def delete_eiep3(request):

    s_rows = request.session['s_rows_eiep3']
    
    if request.method == 'POST':

        if 'confirm' in request.POST:

            qs = EIEP3.objects.filter(
                            icp_identifier__price_category_code__network__in=[item[1] for item in s_rows],
                            icp_identifier__customer_no__in=[item[2] for item in s_rows],
                            energy_flow_direction__in=[item[3] for item in s_rows],
                            )
                            
            dt_range = [[datetime.strptime(item[0],'%Y%m'),
                datetime.strptime(item[0],'%Y%m') + pd.offsets.MonthEnd(0)] for item in s_rows]
            
            date_query = Q(date__range=dt_range[0])

            for t in dt_range[1:]:
                date_query |= Q(date__range=t)

            qs = qs.filter(date_query).order_by('date',)

            qs.delete()

            return redirect('/network/')

    context = {
        "s_rows":s_rows
    }

    return render(request, 'network/deleteview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def delete_eiep4(request, pk):

    deleteObj = EIEP4.objects.get(id=pk)

    if request.method == "POST":
        deleteObj.delete()
        messages.info(request, 'Row deleted')
        return redirect('/network/')
    
    context = {
        's_rows':deleteObj,
        }

    return render(request, 'network/deleteview.html', context)