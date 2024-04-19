from django.contrib import admin
from .models import *
from customers.admin import CustomerNameFilter
from network.resource import *
from .forms import *
from import_export.admin import ImportExportModelAdmin
from utils.inputs.network import *
import calendar
from utils.inputs.aws import download_single_from_s3, download_multiple_from_s3
from django.http import HttpResponse, HttpResponseRedirect
from django.db.models.functions import TruncMonth
from datetime import datetime
from django.shortcuts import render, redirect
from django.urls import path

from django.contrib import messages
from tablib import Dataset

# Register your models here.
@admin.register(EIEP1)
class EIEP1Admin(ImportExportModelAdmin):
    resource_class = EIEP1Resource
    list_display = [
        'icp_identifier',
        'customer_no',
        'network_participant',
        'start_date',
        'end_date',
        'price_description',
        'uom',
        'unit_quantity',
        'meter_read_status',
        'poc',
        'price_component_code',
        'fixed_variable',
        'network_charge',
        'report_month',
        'energy_flow_direction',]
    list_filter = ('network_participant',CustomerNameFilter,'report_month','meter_read_status','fixed_variable','energy_flow_direction',)
    actions = ['export','send']
    date_hierarchy = 'start_date'
    search_fields = [
        'icp_identifier_id__icp_identifier',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',
        'network_participant',
        'price_description',
        'poc',
        'price_component_code',
        'report_month',]

    def export(self, request, queryset):
        # Initial setup of data
        form = HeaderRecordForm(initial={'file_type': 'ICPMMRM', 'eiep_version': 11.1})

        if 'apply' in request.POST:

            form = HeaderRecordForm(request.POST)

            if form.is_valid():

                try:
                    instance = form.save(commit=False)
                    qs = queryset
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
                    recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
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

                except Exception as e:
                    self.message_user(request, 'Only one network allowed at a time, {}'.format(e), level=messages.WARNING)

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in EIEP format"

    def send(self, request, queryset):
        # Initial setup of data
        form = HeaderRecordForm(initial={'file_type': 'ICPMMRM', 'eiep_version': 11.1})
        
        if 'apply' in request.POST:

            form = HeaderRecordForm(request.POST)

            if form.is_valid():
                
                try:
                    # Retrieving data
                    instance = form.save(commit=False)
                    qs = queryset

                    # Retrieve fields in order of intended output
                    all_fields = [
                        [f.name for f in EIEP1._meta.get_fields()][1],
                        'icp_identifier__icp_identifier']
                    all_fields += [f.name for f in EIEP1._meta.get_fields()][3:]
                    qs.order_by('-report_month',)

                    qs_file = qs.values_list(*all_fields)
                    df = pd.DataFrame(list(qs_file), dtype=str)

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
                    recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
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

                    # Creating data object
                    data = df.values.tolist()
                    data.insert(0, hdr)

                    # Constructing filename and upload
                    s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                        file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

                    # Send to SFTP
                    upload(data=data,s_filename=s_filename,host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst,)
                    self.message_user(request,"Sent {} records to Registry via SFTP".format(queryset.count()))
                    # qs.delete()     # Retain file(s) after sending

                    return redirect('/admin/network/eiep1/')
                
                except Exception as e:
                    self.message_user(request, 'Only one network allowed at a time, {}'.format(e), level=messages.WARNING)
        
        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
                }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_eiep1/', self.admin_site.admin_view(self.create_eiep1), name='create_eiep1')
        ]
        return my_urls + urls

    def create_eiep1(self, request):
        request.current_app = self.admin_site.name

        if request.method == 'POST':
            form = BillingFormNetwork(request.POST)

            if form.is_valid():
                cd = form.cleaned_data
                billing_month = int(datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)
                recipient_participant = cd.get('recipient_participant')
                file_status = cd.get('file_status')
            
                df = s_eiep1(billing_month=billing_month, billing_year=billing_year, network=recipient_participant, file_status=file_status)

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


        form = BillingFormNetwork()

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create EIEP1 Detailed Billing & Volume Information submission file",
        })

        return render(request, 'admin/confirm.html', context)


@admin.register(EIEP3)
class EIEP3Admin(ImportExportModelAdmin):
    resource_class = EIEP3Resource
    list_display = ['icp_identifier','reading_type','date','trading_period','active_energy','reactive_energy','apparent_energy','energy_flow_direction']
    list_filter = ('icp_identifier__network',CustomerNameFilter,'reading_type','energy_flow_direction',)
    date_hierarchy = 'date'
    actions = ['export','send']
    search_fields = ['icp_identifier_id__icp_identifier',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',]

    def export(self, request, queryset):
        # Initial setup of data
        form = HeaderRecordForm(initial={'file_type': 'ICPHH', 'eiep_version': 11})

        if 'apply' in request.POST:

            form = HeaderRecordForm(request.POST)

            if form.is_valid():

                try:
                    # Retrieving data
                    instance = form.save(commit=False)          
                    qs = queryset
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
                    recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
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

                except Exception as e:
                    self.message_user(request, 'Only one network allowed at a time, {}'.format(e), level=messages.WARNING)

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in EIEP format"

    def send(self, request, queryset):
        # Initial setup of data
        form = HeaderRecordForm(initial={'file_type': 'ICPHH', 'eiep_version': 11})
        
        if 'apply' in request.POST:

            form = HeaderRecordForm(request.POST)

            if form.is_valid():

                try:
                    # Retrieving data
                    instance = form.save(commit=False)          
                    qs = queryset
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
                    recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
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
                    # Creating data object
                    data = df.values.tolist()
                    data.insert(0, hdr)

                    # Constructing filename and upload
                    s_filename = trader + '_' + utility_type + '_' + recipient_participant + '_' + \
                        file_type + '_' + report_month + '_' + report_run_date_fn + '_' + unique_file_id + '.txt'

                    # Send to SFTP
                    upload(data=data,s_filename=s_filename,host=host_rgst,user=user_rgst,pw=pw_rgst,port=port_rgst,)
                    self.message_user(request,"Sent {} records to Registry via SFTP".format(queryset.count()))
                    # queryset.delete()     # Retain file(s) after sending

                    return redirect('/admin/network/eiep3/')

                except Exception as e:
                    self.message_user(request, 'Only one network allowed at a time, {}'.format(e), level=messages.WARNING)
        
        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
                }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_eiep3/', self.admin_site.admin_view(self.create_eiep3), name='create_eiep3')
        ]
        return my_urls + urls

    def create_eiep3(self, request):
        request.current_app = self.admin_site.name

        if request.method == 'POST':
            form = BillingFormNetwork(request.POST)

            if form.is_valid():
                cd = form.cleaned_data
                billing_month = int(datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)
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


        form = BillingFormNetwork()

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create EIEP3 HH Metering Information submission file",
        })

        return render(request, 'admin/confirm.html', context)


@admin.register(EIEP4)
class EIEP4Admin(ImportExportModelAdmin):
    resource_class = EIEP4Resource
    list_display = ['icp_identifier','customer_no','customer_name','email','event_date','disconnection_restriction','medical_restriction_type','finalled_date','consumption_month',]
    list_filter = ('icp_identifier__network',CustomerNameFilter,'event_date','finalled_date','consumption_month',)
    date_hierarchy = 'event_date'
    actions = ['export','send']
    search_fields = ['icp_identifier__icp_identifier','customer_no','customer_name','email','consumption_month',]

    def export(self, request, queryset):
        # Initial setup of data
        form = HeaderRecordForm(initial={'file_type': 'CUSIN', 'eiep_version': 11})

        if 'apply' in request.POST:

            form = HeaderRecordForm(request.POST)

            if form.is_valid():

                try:
                    # Retrieving data
                    instance = form.save(commit=False)          

                    qs = queryset

                    # Retrieve fields in order of intended output
                    all_fields = [f.name for f in EIEP4._meta.get_fields() if f.name not in ['consumption_month']][1:]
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
                    billing_cycle = max(list(set(list(qs.values_list('consumption_month', flat=True)))))
                    billing_month = int(billing_cycle.split('/')[0])
                    billing_year = int(billing_cycle.split('/')[1])
                    _, num_days = calendar.monthrange(billing_year, billing_month)

                    file_type = instance.file_type
                    eiep_version = instance.eiep_version
                    sender = trader
                    sent_on_behalf = trader
                    recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
                    report_run_date_hdr = ts.strftime("%d/%m/%Y")
                    report_run_date_fn = ts.strftime("%Y%m%d")
                    report_run_time = ts.strftime('%H:%M:%S')
                    unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
                    detail_records = len(qs.values_list('detail_record_type', flat=True))

                    report_period_start = datetime(billing_year, billing_month, 1).date().strftime("%d/%m/%Y")
                    report_period_end = datetime(billing_year, billing_month, calendar.monthrange(billing_year, billing_month)[1]).date().strftime("%d/%m/%Y")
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
            
                except Exception as e:
                    self.message_user(request, 'Only one network allowed at a time, {}'.format(e), level=messages.WARNING)

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in EIEP format"

    def send(self, request, queryset):
        # Initial setup of data
        form = HeaderRecordForm(initial={'file_type': 'CUSIN', 'eiep_version': 11})
        
        if 'apply' in request.POST:

            form = HeaderRecordForm(request.POST)

            if form.is_valid():

                try:
                    # Retrieving data
                    instance = form.save(commit=False)          

                    qs = queryset

                    # Retrieve fields in order of intended output
                    all_fields = [f.name for f in EIEP4._meta.get_fields() if f.name not in ['consumption_month']][1:]
                    all_fields = [a.replace('icp_identifier', 'icp_identifier__icp_identifier') for a in all_fields]
                    qs.order_by('-event_date',)

                    qs_file = qs.values_list(*all_fields)        # or .values() which will include headers
                    df = pd.DataFrame(list(qs_file), dtype=str)

                    # Formatting date and meter_read_status columns 
                    for i in [-1,-9]:
                        df.iloc[:,i] = pd.to_datetime(df.iloc[:,i])
                        df.iloc[:,i] = df.iloc[:,i].apply(lambda x: x.strftime('%d/%m/%Y') if pd.notnull(x) else '')

                    # Header record
                    ts = datetime.now()
                    billing_cycle = max(list(set(list(qs.values_list('consumption_month', flat=True)))))
                    billing_month = int(billing_cycle.split('/')[0])
                    billing_year = int(billing_cycle.split('/')[1])
                    _, num_days = calendar.monthrange(billing_year, billing_month)

                    file_type = instance.file_type
                    eiep_version = instance.eiep_version
                    sender = trader
                    sent_on_behalf = trader
                    recipient_participant = str(*set(qs.values_list('icp_identifier__network',flat=True).distinct()))
                    report_run_date_hdr = ts.strftime("%d/%m/%Y")
                    report_run_date_fn = ts.strftime("%Y%m%d")
                    report_run_time = ts.strftime('%H:%M:%S')
                    unique_file_id = ts.strftime("%Y%m%d") + ts.strftime('%H%M%S')
                    detail_records = len(qs_file.values_list('detail_record_type', flat=True))

                    report_period_start = datetime(billing_year, billing_month, 1).date().strftime("%d/%m/%Y")
                    report_period_end = datetime(billing_year, billing_month, calendar.monthrange(billing_year, billing_month)[1]).date().strftime("%d/%m/%Y")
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
                    self.message_user(request,"Sent {} records to Registry via SFTP".format(queryset.count()))
                    # qs.delete()     # Retain file(s) after sending

                    return redirect('/admin/network/eiep4/')

                except Exception as e:
                    self.message_user(request, 'Only one network allowed at a time, {}'.format(e), level=messages.WARNING)
        
        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
                }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_eiep4/', self.admin_site.admin_view(self.create_eiep4), name='create_eiep4')
        ]
        return my_urls + urls

    def create_eiep4(self, request):
        request.current_app = self.admin_site.name

        if request.method == 'POST':
            form = BillingFormNetwork(request.POST)

            if form.is_valid():
                cd = form.cleaned_data
                billing_month = int(datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)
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


        form = BillingFormNetwork()

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create EIEP4 Customer Information submission file",
        })

        return render(request, 'admin/confirm.html', context)


@admin.register(NetworkNotifications)
class NetworkNotificationsAdmin(ImportExportModelAdmin):
    list_display = ['date_received','filepath','filename','comment',]
    date_hierarchy = 'date_received'
    search_fields = ['comment']
    actions = ImportExportModelAdmin.actions + ['download']

    def download(self, request, queryset):
        # add download limit of 10 files only - else raise error message
       
        if len(queryset)==1:
            for f in queryset:
                remote_key = f.filepath + '/' + f.filename
                url = download_single_from_s3(bucket_name=bucket, remote_key=remote_key, expires_in=600)
                return HttpResponseRedirect(url)

        elif len(queryset)!=1:
            zip_filename, zf, byte_stream = download_multiple_from_s3(queryset, expires_in=600)
            response = HttpResponse(byte_stream.getvalue(), content_type="application/x-zip-compressed")
            response['Content-Disposition'] = 'attachment; filename=%s' % zip_filename

            return response

        return redirect('/admin/network/networknotifications/')
    
    download.short_description = "Download selected file(s)"