from django.contrib import admin
from django.db.models import query
from nested_admin import NestedStackedInline, NestedModelAdmin
from django.template.defaultfilters import escape
from import_export.admin import ImportExportModelAdmin
from .models import *
from .resource import *
import csv
from utils.inputs.registry import *
from django.http import HttpResponse, HttpResponseRedirect
from django import forms
from django.shortcuts import render, redirect
from django.utils.html import format_html
from utils.inputs.aws import download_single_from_s3, download_multiple_from_s3

# Generic classes
class CommentBox(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

switch_breach = {
    'AN': {'view':'answitch','text':'Add AN'},
    'CS': {'view':'csswitchinstallation', 'text':'Add CS'},
    'T2': {'view':'csswitchinstallation','text':'Add CS'},
    'RR': {'view':'rrswitchinstallation','text':'Add RR'},
    'AC': {'view':'acswitch','text':'Add AC'},
    'NW': {'view':'nwswitch','text':'Add NW'},
    'AW': {'view':'awswitch','text':'Add AW'},
}

# Switching classes
@admin.register(SwitchNotifications)
class SwitchNotificationsAdmin(ImportExportModelAdmin):
    resource_class = SwitchNotificationsResource
    list_display = ('due_date','days_due','icp_identifier','switch_type','breach_type','defaulting_participant','show_url')
    list_filter = ('defaulting_participant','other_participant','switch_type','breach_type','due_date')
    date_hierarchy = 'due_date'

    def show_url(self, obj):
        url = reverse('admin:%s_%s_add' % ('switching', switch_breach[obj.breach_type]['view']))
        if obj.defaulting_participant == trader:
            return format_html("<a href='{}?icp_identifier={}'>{}</a>", url, obj.icp_identifier, switch_breach[obj.breach_type]['text'])
        else:
            return None
    
    show_url.short_description = 'Recommended action'

@admin.register(RegistryNotifications)
class RegistryNotificationsAdmin(ImportExportModelAdmin):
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

        return redirect('/admin/switching/registrynotifications/')
    
    download.short_description = "Download selected file(s)"


@admin.register(NTSwitch)
class NTSwitchAdmin(admin.ModelAdmin):
    list_display = ('icp_identifier', 'property_name', 'transfer_date', 'switch_type', 'proposed_profiles', 'user_reference')
    list_filter = ('icp_identifier',)
    actions = ['export','send']
    autocomplete_fields = ['proposed_anzsic']

    def export(self, request, queryset):
            
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in NTSwitch._meta.get_fields()]
                for i, n in enumerate(all_fields):
                    if n == 'proposed_anzsic':
                        all_fields[i] = 'proposed_anzsic__code_value'

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchnt(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHNT', data=df, ref=str(ref))

                s_filename = 'NT' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
            # Initial setup of data
            form = CommentBox()

            if 'apply' in request.POST:

                form = CommentBox(request.POST)

                if form.is_valid():

                    cd = form.cleaned_data
                    ref = cd.get('comment')

                    qs = queryset
                    all_fields = [f.name for f in NTSwitch._meta.get_fields()]
                    for i, n in enumerate(all_fields):
                        if n == 'proposed_anzsic':
                            all_fields[i] = 'proposed_anzsic__code_value'

                    # Set up data
                    qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                    df = pd.DataFrame(list(qs), dtype=str)

                    df = s_switchnt(df=df, trader=trader)
                    data, ts = add_header(trader=trader, process_identifier='RQSWITCHNT', data=df, ref=str(ref))

                    s_filename = 'NT' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                    # CSV export
                    upload(data=data,
                            s_filename=s_filename,
                            host=host_rgst,
                            user=user_rgst,
                            pw=pw_rgst,
                            port=port_rgst,                  
                            sftp_dir='toreg'
                            )
                    self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                    queryset.delete()
                    return redirect('/admin/switching/ntswitch/')

            context = {
                "form": form,
                "action_name": "send",
                "button_text": "Send via SFTP",
                "objects": queryset,
                "title":"Send to Registry",
                }

            return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

@admin.register(ANSwitch)
class ANSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in ANSwitch._meta.get_fields()]
    list_filter = ('icp_identifier',)
    actions = ['export','send']

    def export(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():
                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in ANSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchan(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHAN', data=df, ref=str(ref))

                s_filename = 'AN' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():
                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in ANSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchan(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHAN', data=df, ref=str(ref))

                s_filename = 'AN' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
                upload(data=data,
                        s_filename=s_filename,
                        host=host_rgst,
                        user=user_rgst,
                        pw=pw_rgst,
                        port=port_rgst,                  
                        sftp_dir='toreg'
                        )
                self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                queryset.delete()
                return redirect('/admin/switching/answitch/')

        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
            }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"


@admin.register(NWSwitch)
class NWSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in NWSwitch._meta.get_fields()]
    list_filter = ('icp_identifier',)
    actions = ['export', 'send']

    def export(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():
                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in NWSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchnw(df=df,trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHNW', data=df, ref=str(ref))

                s_filename = 'NW' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
                
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():
                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in NWSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchnw(df=df,trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHNW', data=df, ref=str(ref))

                s_filename = 'NW' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
                upload(data=data,
                        s_filename=s_filename,
                        host=host_rgst,
                        user=user_rgst,
                        pw=pw_rgst,
                        port=port_rgst,                  
                        sftp_dir='toreg'
                        )
                self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                queryset.delete()
                return redirect('/admin/switching/answitch/')

        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
            }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"


@admin.register(AWSwitch)
class AWSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in AWSwitch._meta.get_fields()]
    list_filter = ('icp_identifier',)
    actions = ['export', 'send']

    def export(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():
                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in AWSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchaw(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHAW', data=df, ref=str(ref))

                s_filename = 'AW' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in AWSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchaw(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHAW', data=df, ref=str(ref))

                s_filename = 'AW' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
                upload(data=data,
                        s_filename=s_filename,
                        host=host_rgst,
                        user=user_rgst,
                        pw=pw_rgst,
                        port=port_rgst,                  
                        sftp_dir='toreg'
                        )
                self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                queryset.delete()
                return redirect('/admin/switching/answitch/')

        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
            }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

@admin.register(ACSwitch)
class ACSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in ACSwitch._meta.get_fields()]
    list_filter = ('icp_identifier',)
    actions = ['export', 'send']

    def export(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():
                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in ACSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchac(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHAC', data=df, ref=str(ref))
                
                s_filename = 'AC' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset
                all_fields = [f.name for f in ACSwitch._meta.get_fields()]

                # Set up data
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = s_switchac(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHAC', data=df, ref=str(ref))
                
                s_filename = 'AC' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
                upload(data=data,
                        s_filename=s_filename,
                        host=host_rgst,
                        user=user_rgst,
                        pw=pw_rgst,
                        port=port_rgst,                  
                        sftp_dir='toreg'
                        )
                self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                queryset.delete()
                return redirect('/admin/switching/answitch/')

        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send to Registry",
            }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"


# CS Switches
class CSSwitchChannelsInline(NestedStackedInline):
    model = CSSwitchChannels
    extra = 0

class CSSwitchComponentInline(NestedStackedInline):
    model = CSSwitchComponent
    inlines = [CSSwitchChannelsInline,]
    extra = 1

class CSSwitchInstallationAdmin(NestedModelAdmin):
    inlines = [CSSwitchComponentInline,]
    list_display = (
        'icp_identifier',
        'transfer_date',
        'meter_installation_id',
        'average_daily_consumption',
        'meter_serials',
        'meter_channels',
        'meter_config',
        )
    list_filter = ('icp_identifier',)
    actions = ['export','send']
    
    def meter_serials(self, obj):
        return ", ".join([str(k.meter_serial_id) for k in obj.csswitchcomponent_set.all()])

    def meter_channels(self, obj):
        return ", ".join([str(k.channel_number) for k in obj.csswitchcomponent_set.all() for k in k.csswitchchannels_set.all()])

    def meter_config(self, obj):
        x = [{ str(k.meter_serial_id): str(k.channel_number) } for k in obj.csswitchcomponent_set.all() for k in k.csswitchchannels_set.all()]
        z_dict = {k: [d.get(k) for d in x if d.get(k)!= None] for k in set().union(*x)}
        return z_dict

    def export(self, request, queryset):
        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

                # New code to reverse lookup foreign keys to fina all channels, then merge querysets
                d_map, qs_merged = {}, ''
                for k in qs:
                # For each installation, get component
                    ls_components = k.csswitchcomponent_set.all()
                    d_map['I-'+str(k.meter_installation_id)] = {}
               
                    for j in ls_components:
                    # For each component, get channel
                        ls_channels = j.csswitchchannels_set.all()
                        d_map['I-'+str(k.meter_installation_id)][str(j.meter_serial_id)] = ls_channels
                        # Merge the queryset on Channel model to form single queryset  
                        if qs_merged:
                            qs_merged = qs_merged | ls_channels    
                        else:
                            qs_merged = ls_channels
               
                qs = qs_merged
                # Goes back to the original code
                all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in CSSwitchInstallation._meta.get_fields()][2:]
                all_fields.extend(['meter_serial_id__' + f.name for f in CSSwitchComponent._meta.get_fields()][3:])
                all_fields.extend([f.name for f in CSSwitchChannels._meta.get_fields()][2:])

                # Set up data
                qs = qs.values(*all_fields)      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                for i, val in enumerate(df.columns.values):
                    col_name = val[max(0,val.rfind('__')):].replace('__','')
                    df.columns.values[i] = col_name

                df.insert(6, 'meter_installation_id_1', df['meter_installation_id'].values.tolist(), allow_duplicates=True)
                df.insert(10, 'meter_installation_id_2', df['meter_installation_id'].values.tolist(), allow_duplicates=True)
                df.insert(11, 'meter_serial_id_1', df['meter_serial_id'].values.tolist(), allow_duplicates=True)

                df = s_switchcs(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHCS', data=df, ref=str(ref))

                s_filename = 'CS' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):

        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

                # New code to reverse lookup foreign keys to fina all channels, then merge querysets
                d_map, qs_merged = {}, ''
                for k in qs:
                # For each installation, get component
                    ls_components = k.csswitchcomponent_set.all()
                    d_map['I-'+str(k.meter_installation_id)] = {}
               
                    for j in ls_components:
                    # For each component, get channel
                        ls_channels = j.csswitchchannels_set.all()
                        d_map['I-'+str(k.meter_installation_id)][str(j.meter_serial_id)] = ls_channels
                        # Merge the queryset on Channel model to form single queryset  
                        if qs_merged:
                            qs_merged = qs_merged | ls_channels    
                        else:
                            qs_merged = ls_channels
               
                qs = qs_merged
                # Goes back to the original code
                all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in CSSwitchInstallation._meta.get_fields()][2:]
                all_fields.extend(['meter_serial_id__' + f.name for f in CSSwitchComponent._meta.get_fields()][3:])
                all_fields.extend([f.name for f in CSSwitchChannels._meta.get_fields()][2:])

                # Set up data
                qs = qs.values(*all_fields)      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                for i, val in enumerate(df.columns.values):
                    col_name = val[max(0,val.rfind('__')):].replace('__','')
                    df.columns.values[i] = col_name

                df.insert(6, 'meter_installation_id_1', df['meter_installation_id'].values.tolist(), allow_duplicates=True)
                df.insert(10, 'meter_installation_id_2', df['meter_installation_id'].values.tolist(), allow_duplicates=True)
                df.insert(11, 'meter_serial_id_1', df['meter_serial_id'].values.tolist(), allow_duplicates=True)

                df = s_switchcs(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHCS', data=df, ref=str(ref))

                s_filename = 'CS' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # Send to Registry via SFTP
                upload(data=data,
                    s_filename=s_filename,
                    host=host_rgst,
                    user=user_rgst,
                    pw=pw_rgst,
                    port=port_rgst,                  
                    sftp_dir='toreg'
                    )
                self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                queryset.delete()
                return redirect('/admin/switching/csswitchinstallation/')

        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send via SFTP in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

admin.site.register(CSSwitchInstallation, CSSwitchInstallationAdmin)

# RR Switches
class RRSwitchChannelsInline(NestedStackedInline):
    model = RRSwitchChannels
    extra = 0

class RRSwitchComponentInline(NestedStackedInline):
    model = RRSwitchComponent
    inlines = [RRSwitchChannelsInline,]
    extra = 1

class RRSwitchInstallationAdmin(NestedModelAdmin):
    inlines = [RRSwitchComponentInline,]
    list_display = (
        'icp_identifier',
        'meter_installation_id',
        'meter_serials',
        'meter_channels',
        'meter_config',
        )
    list_filter = ('icp_identifier',)
    actions = ['export','send',]

    def meter_serials(self, obj):
        return ", ".join([str(k.meter_serial_id) for k in obj.rrswitchcomponent_set.all()])

    def meter_channels(self, obj):
        return ", ".join([str(k.channel_number) for k in obj.rrswitchcomponent_set.all() for k in k.rrswitchchannels_set.all()])

    def meter_config(self, obj):
        x = [{ str(k.meter_serial_id): str(k.channel_number) } for k in obj.rrswitchcomponent_set.all() for k in k.rrswitchchannels_set.all()]
        z_dict = {k: [d.get(k) for d in x if d.get(k)!= None] for k in set().union(*x)}
        return z_dict

    def export(self, request, queryset):

        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

                # New code to reverse lookup foreign keys to fina all channels, then merge querysets
                d_map, qs_merged = {}, ''
                for k in qs:
                # For each installation, get component
                    ls_components = k.rrswitchcomponent_set.all()
                    d_map['I-'+str(k.meter_installation_id)] = {}
               
                    for j in ls_components:
                    # For each component, get channel
                        ls_channels = j.rrswitchchannels_set.all()
                        d_map['I-'+str(k.meter_installation_id)][str(j.meter_serial_id)] = ls_channels
                        # Merge the queryset on Channel model to form single queryset  
                        if qs_merged:
                            qs_merged = qs_merged | ls_channels    
                        else:
                            qs_merged = ls_channels
               
                qs = qs_merged
                # Goes back to the original code
                all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in RRSwitchInstallation._meta.get_fields()][2:]
                all_fields.extend(['meter_serial_id__' + f.name for f in RRSwitchComponent._meta.get_fields()][3:])
                all_fields.extend([f.name for f in RRSwitchChannels._meta.get_fields()][2:])

                # Set up data
                qs = qs.values(*all_fields)      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                for i, val in enumerate(df.columns.values):
                    col_name = val[max(0,val.rfind('__')):].replace('__','')
                    df.columns.values[i] = col_name

                df = s_switchrr(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHRR', data=df, ref=str(ref))

                s_filename = 'RR' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # CSV export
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
            "title":"Export as CSV in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    export.short_description = "Export in Registry format"

    def send(self, request, queryset):

        # Initial setup of data
        form = CommentBox()

        if 'apply' in request.POST:

            form = CommentBox(request.POST)

            if form.is_valid():

                # Initial setup of data
                cd = form.cleaned_data
                ref = cd.get('comment')

                qs = queryset

                # New code to reverse lookup foreign keys to fina all channels, then merge querysets
                d_map, qs_merged = {}, ''
                for k in qs:
                # For each installation, get component
                    ls_components = k.rrswitchcomponent_set.all()
                    d_map['I-'+str(k.meter_installation_id)] = {}
               
                    for j in ls_components:
                    # For each component, get channel
                        ls_channels = j.rrswitchchannels_set.all()
                        d_map['I-'+str(k.meter_installation_id)][str(j.meter_serial_id)] = ls_channels
                        # Merge the queryset on Channel model to form single queryset  
                        if qs_merged:
                            qs_merged = qs_merged | ls_channels    
                        else:
                            qs_merged = ls_channels
               
                qs = qs_merged
                # Goes back to the original code
                all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in RRSwitchInstallation._meta.get_fields()][2:]
                all_fields.extend(['meter_serial_id__' + f.name for f in RRSwitchComponent._meta.get_fields()][3:])
                all_fields.extend([f.name for f in RRSwitchChannels._meta.get_fields()][2:])

                # Set up data
                qs = qs.values(*all_fields)      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                for i, val in enumerate(df.columns.values):
                    col_name = val[max(0,val.rfind('__')):].replace('__','')
                    df.columns.values[i] = col_name

                df = s_switchrr(df=df, trader=trader)
                data, ts = add_header(trader=trader, process_identifier='RQSWITCHRR', data=df, ref=str(ref))

                s_filename = 'RR' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'

                # Send to Registry via SFTP
                upload(data=data,
                    s_filename=s_filename,
                    host=host_rgst,
                    user=user_rgst,
                    pw=pw_rgst,
                    port=port_rgst,                  
                    sftp_dir='toreg'
                    )
                self.message_user(request,"Sent {} ICP to Registry via SFTP".format(queryset.count()))
                queryset.delete()
                return redirect('/admin/switching/rrswitchinstallation/')

        context = {
            "form": form,
            "action_name": "send",
            "button_text": "Send via SFTP",
            "objects": queryset,
            "title":"Send via SFTP in Registry format",
            }

        return render(request, 'admin/confirm.html', context)

    send.short_description = "Send via SFTP"

admin.site.register(RRSwitchInstallation, RRSwitchInstallationAdmin)