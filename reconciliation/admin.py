from django.contrib import admin
from django.contrib import messages
from .forms import *
from reconciliation.resource import *
from import_export.admin import ImportExportModelAdmin
from django.shortcuts import render, redirect
from django.urls import path
import datetime
from utils.inputs.aws import download_single_from_s3, download_multiple_from_s3
from django.http import HttpResponse, HttpResponseRedirect

from utils.inputs.reconciliation import *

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
    list_filter = ('network','poc')
    search_fields = ['network','poc','loss_category_code',]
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

                qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs_file), dtype=str)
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

    export.short_description = "Export in RM format"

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

                    qs_file = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                    df = pd.DataFrame(list(qs_file), dtype=str)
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
                    if result[s_filename][1].decode("utf-8")=='100%':       # maybe something wrong here
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                        qs.delete()     # Delete the selected file(s)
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

    def get_urls(self):
            urls = super().get_urls()
            my_urls = [
                path('create_hhrvols/', self.admin_site.admin_view(self.create_hhrvols), name='create_hhrvols')
            ]
            return my_urls + urls
    
    def create_hhrvols(self, request):
        request.current_app = self.admin_site.name

        form = BillingForm(request.POST)

        if 'apply' in request.POST:

            if form.is_valid():

                cd = form.cleaned_data
                billing_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

                df = s_hhrvols(billing_month=billing_month, billing_year=billing_year)
                try:
                    tp = len(df.columns) + len(df.index.levels)
                except:
                    tp = len(df.columns)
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

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create HHRVOLS submission file",
        })

        return render(request, 'admin/confirm.html', context)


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
    search_fields = ['network','poc','consumption_period',]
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

    export.short_description = "Export in RM format"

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
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                        qs.delete()     # Delete the selected file(s)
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

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_icpdays/', self.admin_site.admin_view(self.create_icpdays), name='create_icpdays')
        ]
        return my_urls + urls

    def create_icpdays(self, request):
        request.current_app = self.admin_site.name

        form = BillingForm(request.POST)

        if request.method=='POST':
            if form.is_valid():
                cd = form.cleaned_data
                billing_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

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

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create ICPDAYS submission file",
        })

        return render(request, 'admin/confirm.html', context)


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
    search_fields = ['network','consumption_period','poc']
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

    export.short_description = "Export in RM format"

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
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                        qs.delete()     # Delete the selected file(s)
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

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_billed/', self.admin_site.admin_view(self.create_billed), name='create_billed')
        ]
        return my_urls + urls

    def create_billed(self, request):
        request.current_app = self.admin_site.name
        form = BillingForm(request.POST)

        if request.method=='POST':
            if form.is_valid():

                cd = form.cleaned_data
                billing_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

                df = s_billed(billing_month=billing_month, billing_year=billing_year)

                cols = [f.name for f in Billed._meta.get_fields() if f.name not in ['id']]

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

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create BILLED submission file",
        })

        return render(request, 'admin/confirm.html', context)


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
    list_filter = ('network','poc','consumption_period','flow_direction')
    search_fields = ['icp_identifier','poc','network','consumption_period']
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

    export.short_description = "Export in RM format"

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
                        self.message_user(request,"Sent {} records to RM via SFTP".format(queryset.count()))
                        qs.delete()     # Delete the selected file(s)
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

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_hhraggr/', self.admin_site.admin_view(self.create_hhraggr), name='create_hhraggr')
        ]
        return my_urls + urls

    def create_hhraggr(self, request):
        request.current_app = self.admin_site.name

        form = BillingForm(request.POST)

        if request.method=='POST':
            if form.is_valid():
                cd = form.cleaned_data
                billing_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                billing_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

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

        context = self.admin_site.each_context(request)
        context.update({
            "form": form,
            "action_name": "create",
            "button_text": "Create Now",
            "title":"Create HHRAGGR submission file",
        })

        return render(request, 'admin/confirm.html', context)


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
    actions = ['download']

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

        return redirect('/admin/reconciliation/reconciliationnotifications/')
    
    download.short_description = "Download selected file(s)"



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