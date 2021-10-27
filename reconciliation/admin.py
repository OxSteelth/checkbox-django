from django.contrib import admin
import reconciliation.models
from reconciliation.resource import *
from import_export.admin import ImportExportModelAdmin
from django.shortcuts import render, redirect

import datetime
import calendar
from django import forms

from utils.inputs.reconciliation import *

# Generic Classes

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class HeaderForm(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

# Register your models here.

@admin.register(HHRVols)
class HHRVolsAdmin(ImportExportModelAdmin):
    resource_class = HHRVolsResource
    list_display = (
        'date',
        'poc',
        'network',
        'rec_type',
        'profiles',
        'loss_category_code',
        'flow_direction',
        'dedicated_nsp',
        'checksum',
        )
    list_filter = ('network','poc','loss_category_code')
    search_fields = ['price_category_code']
    date_hierarchy = 'date'
    actions = ['export','send']

    def export(self, request, queryset):
            
        # Initial setup of data
        form = HeaderForm()

        if 'apply' in request.POST:

            form = HeaderForm(request.POST)

            if form.is_valid():

                # Get data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

                billing_month = ''
                billing_year = ''

                all_fields = [f.name for f in HHRVols._meta.get_fields()]

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)
                df['date'] = pd.to_datetime(df['date'])
                billing_month = min(df['date']).month
                billing_year = min(df['date']).year
                df['date'] = df['date'].dt.strftime('%d/%m/%Y')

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

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in RM format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
            # Initial setup of data
            form = HeaderForm()

            if 'apply' in request.POST:

                form = HeaderForm(request.POST)

                if form.is_valid():

                    # Get selected rows data as queryset
                    cd = form.cleaned_data
                    ref = cd.get('comment')

                    qs = queryset

                    # Formatting of queryset into df
                    all_fields = [f.name for f in HHRVols._meta.get_fields()]

                    qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                    df = pd.DataFrame(list(qs), dtype=str)
                    df['date'] = pd.to_datetime(df['date'])
                    billing_month = min(df['date']).month
                    billing_year = min(df['date']).year
                    df['date'] = df['date'].dt.strftime('%d/%m/%Y')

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
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                    else:
                        self.message_user(request,result)
                
                    form = HeaderForm()

                    return redirect('/admin/reconciliation/hhrvols/')

            context = {
                "form": form,
                "action_name": "send",
                "button_text": "Send via SFTP",
                "objects": queryset,
                "title":"Send to Registry",
                }

            return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"


@admin.register(ICPDays)
class ICPDaysAdmin(ImportExportModelAdmin):
    resource_class = ICPDaysResource
    list_display = (
        'network',
        'consumption_period',
        'poc',
        'metering_type',
        'rec_participant',
        'active_icp_days',
        )
    list_filter = ('network','poc','consumption_period')
    search_fields = ['poc']
    actions = ['export','send']

    def export(self, request, queryset):
            
        # Initial setup of data
        form = HeaderForm()

        if 'apply' in request.POST:

            form = HeaderForm(request.POST)

            if form.is_valid():
                cd = form.cleaned_data
                ref = cd.get('comment')

                # Get data
                qs = queryset
    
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

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in RM format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
            # Initial setup of data
            form = HeaderForm()

            if 'apply' in request.POST:

                form = HeaderForm(request.POST)

                if form.is_valid():

                    # Get data
                    cd = form.cleaned_data
                    ref = cd.get('comment')

                    qs = queryset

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

                    result = alt_sftp_put(host=host_rm, user=user_rm, password=pw_rm, data=data, s_filename=s_filename)
                    if result[s_filename][1].decode("utf-8")=='100%':
                        qs.delete()     # Delete the selected file(s)
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                    else:
                        self.message_user(request,result)
                
                    form = HeaderForm()

                    return redirect('/admin/reconciliation/icpdays/')

            context = {
                "form": form,
                "action_name": "send",
                "button_text": "Send via SFTP",
                "objects": queryset,
                "title":"Send to Registry",
                }

            return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"


@admin.register(Billed)
class BilledAdmin(ImportExportModelAdmin):
    resource_class = BilledResource
    list_display = (
        'network',
        'consumption_period',
        'rec_participant',
        'poc',
        'actual_sales_kwh',
        )
    list_filter = ('network','poc','consumption_period')
    search_fields = ['poc']
    actions = ['export','send']

    def export(self, request, queryset):
            
        # Initial setup of data
        form = HeaderForm()

        if 'apply' in request.POST:

            form = HeaderForm(request.POST)

            if form.is_valid():
                # Get data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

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

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in RM format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
            # Initial setup of data
            form = HeaderForm()

            if 'apply' in request.POST:

                form = HeaderForm(request.POST)

                if form.is_valid():

                    # Get data
                    cd = form.cleaned_data
                    ref = cd.get('comment')

                    qs = queryset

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
                        qs.delete()     # Delete the selected file(s)
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                    else:
                        self.message_user(request,result)
                
                    form = HeaderForm()

                    return redirect('/admin/reconciliation/billed/')

            context = {
                "form": form,
                "action_name": "send",
                "button_text": "Send via SFTP",
                "objects": queryset,
                "title":"Send to Registry",
                }

            return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

@admin.register(HHRAggr)
class HHRAggrAdmin(ImportExportModelAdmin):
    resource_class = HHRAggrResource
    list_display = (
        'icp_identifier',
        'poc',
        'network',
        'consumption_period',
        'flow_direction',
        'monthly_qty_kwh',
        )
    list_filter = ('icp_identifier','network','poc','consumption_period')
    search_fields = ['icp_identifier']
    actions = ['export','send']

    def export(self, request, queryset):
            
        # Initial setup of data
        form = HeaderForm()

        if 'apply' in request.POST:

            form = HeaderForm(request.POST)

            if form.is_valid():
                # Get data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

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

        context = {
            "form": form,
            "action_name": "export",
            "button_text": "Export as CSV",
            "objects": queryset,
            "title":"Export as CSV in RM format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
            # Initial setup of data
            form = HeaderForm()

            if 'apply' in request.POST:

                form = HeaderForm(request.POST)

                if form.is_valid():

                    # Get data
                    cd = form.cleaned_data
                    ref = cd.get('comment')

                    qs = queryset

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
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                    else:
                        self.message_user(request,result)
                
                    form = HeaderForm()

                    return redirect('/admin/reconciliation/hhraggr/')

            context = {
                "form": form,
                "action_name": "send",
                "button_text": "Send via SFTP",
                "objects": queryset,
                "title":"Send to Registry",
                }

            return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"


@admin.register(ReconciliationNotifications)
class ReconciliationNotificationsAdmin(ImportExportModelAdmin):
    list_display = (
        'date_received',
        'filepath',
        'filename',
        'comment',
        )
    date_hierarchy = ('date_received')
    search_fields = ['comment']

@admin.register(ICPMiss)
class ICPMissAdmin(ImportExportModelAdmin):
    resource_class = ICPMissResource
    list_display = (
        'icp_identifier',
        'consumption_period',
        'revision_cycle',
        'balancing_area',
        'poc',
        'network',
        'rec_participant',
        'discrepancy_type',
        )
    list_filter = ('rec_participant','network','consumption_period','balancing_area','poc','consumption_period',)
    search_fields = ['consumption_period']

@admin.register(ICPMSum)
class ICPMSumAdmin(ImportExportModelAdmin):
    resource_class = ICPMSumResource
    list_display = (
        'consumption_period',
        'revision_cycle',
        'rec_participant',
        'discrepancies',
        )
    list_filter = ('rec_participant','consumption_period','revision_cycle',)
    search_fields = ['consumption_period']

@admin.register(ICPComp)
class ICPCompAdmin(ImportExportModelAdmin):
    resource_class = ICPCompResource
    list_display = (
        'consumption_period',
        'revision_cycle',
        'balancing_area',
        'poc',
        'network',
        'rec_participant',
        'submission_type',
        'registry_icp_days',
        'icp_days',
        'difference',
        'percentage_difference',
        )
    list_filter = ('rec_participant','consumption_period','revision_cycle','network','poc')
    search_fields = ['consumption_period']

@admin.register(ICPCSum)
class ICPCSumAdmin(ImportExportModelAdmin):
    resource_class = ICPCSumResource
    list_display = (
        'consumption_period',
        'revision_cycle',
        'rec_participant',
        'submission_type',
        'difference',
        )
    list_filter = ('rec_participant','consumption_period','revision_cycle','submission_type')
    search_fields = ['consumption_period']

@admin.register(ESupSub)
class ESupSubAdmin(ImportExportModelAdmin):
    resource_class = ESupSubResource
    list_display = (
        'consumption_period',
        'revision_cycle',
        'balancing_area',
        'rec_participant',
        'total_consumption',
        'total_sales',
        'difference_kwh',
        'sales_submission_ratio',
        )
    list_filter = ('rec_participant','consumption_period','revision_cycle','balancing_area')
    search_fields = ['consumption_period']

@admin.register(Accy)
class AccyAdmin(ImportExportModelAdmin):
    resource_class = AccyResource
    list_display = (
        'consumption_period',
        'revision_cycle',
        'balancing_area',
        'poc',
        'network',
        'rec_participant',
        'submission_type',
        'total_monthly_submission_volume',
        'total_monthly_historical_estimate_volume',
        'percentage_historical_estimate',
        'percentage_variation_initial_revision',
        'percentage_variation_historical_estimate',
        )
    list_filter = ('rec_participant','consumption_period','revision_cycle','balancing_area','poc','network','submission_type',)
    search_fields = ['consumption_period']