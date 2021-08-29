from django.shortcuts import render, redirect, get_object_or_404

from switching.models import *
from .forms import *
import switching.models
from django.contrib import messages
from django import forms

from utils.inputs.registry import *
from utils.inputs.credentials import *
from utils.inputs.registryapi import *
import pandas as pd
from .forms import *
import time
from django.http import HttpResponse
import csv
from datetime import date, datetime, timezone

from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from django.utils.decorators import method_decorator
decorators = [login_required, allowed_users(allowed_roles=['admin'])]

# START OF CLASSES AND FUNCTIONS
from django.urls import reverse
from django.forms.models import inlineformset_factory
from nested_formset import nestedformset_factory
from django.views.generic import (
    CreateView,
    UpdateView,
)

# NOTIFICATIONS
@login_required
@allowed_users(allowed_roles=['admin'])
def delete_rgstfile(request, pk):
    url_name = 'delete_rgstfile'
    rgst_file = RegistryNotifications.objects.get(id=pk)

    if request.method == "POST":
        rgst_file.delete()
        messages.info(request, 'Notification deleted')
        return redirect('/switching/')

    context = {
        'switch_object':rgst_file,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def update_rgstfile(request, pk):

    rgst_file = RegistryNotifications.objects.get(id=pk)
    form = RegistryNotificationsForm(instance=rgst_file)

    if request.method == 'POST':
        form = RegistryNotificationsForm(request.POST, instance=rgst_file)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def delete_switchfile(request, pk):
    url_name = 'delete_switchfile'
    switch_file = SwitchNotifications.objects.get(id=pk)

    if request.method == "POST":
        switch_file.delete()
        messages.info(request, 'Notification deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_file,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def update_switchfile(request, pk):

    switch_file = SwitchNotifications.objects.get(id=pk)
    form = SwitchNotificationsForm(instance=switch_file)

    if request.method == 'POST':
        form = SwitchNotificationsForm(request.POST, instance=switch_file)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)



# Dashboard View
@login_required
@allowed_users(allowed_roles=['admin'])
def home(request):

    switch_files = SwitchNotifications.objects.filter(defaulting_participant=trader).order_by('icp_identifier','-due_date')
    rgst_files = RegistryNotifications.objects.all().order_by('-date_received')

    switch_nt = switching.models.NTSwitch.objects.all().order_by('-transfer_date')
    switch_an = switching.models.ANSwitch.objects.all().order_by('-transfer_date')
    switch_nw = switching.models.NWSwitch.objects.all().order_by('-icp_identifier')
    switch_aw = switching.models.AWSwitch.objects.all().order_by('-icp_identifier')
    switch_ac = switching.models.ACSwitch.objects.all().order_by('-actual_transfer_date')
    switch_cs = switching.models.CSSwitchInstallation.objects.all().order_by('-transfer_date')
    switch_rr = switching.models.RRSwitchInstallation.objects.all().order_by('-transfer_date')

    form = CommentBox(request.POST)

    if request.method == 'POST':

        if 'export_ntswitch' in request.POST:
            messages.info(request, 'Export NT switch file')
            return redirect('/switching/export_ntswitch/')

        if 'send_ntswitch' in request.POST:
            messages.info(request, 'Send NT switch file')
            return redirect('/switching/send_ntswitch/')

        if 'export_answitch' in request.POST:
            messages.info(request, 'Export AN switch file')
            return redirect('/switching/export_answitch/')
        
        if 'send_answitch' in request.POST:
            messages.info(request, 'Send AN switch file')
            return redirect('/switching/send_answitch/')

        if 'export_nwswitch' in request.POST:
            messages.info(request, 'Export NW switch file')
            return redirect('/switching/export_nwswitch/')

        if 'send_nwswitch' in request.POST:
            messages.info(request, 'Send NW switch file')
            return redirect('/switching/send_nwswitch/')

        if 'export_awswitch' in request.POST:
            messages.info(request, 'Export AW switch file')
            return redirect('/switching/export_awswitch/')

        if 'send_awswitch' in request.POST:
            messages.info(request, 'Send AW switch file')
            return redirect('/switching/send_awswitch/')

        if 'export_acswitch' in request.POST:
            messages.info(request, 'Export AC switch file')
            return redirect('/switching/export_acswitch/')
        
        if 'send_acswitch' in request.POST:
            messages.info(request, 'Send AC switch file')
            return redirect('/switching/send_acswitch/')
        
        if 'export_csswitch' in request.POST:
            messages.info(request, 'Export CS switch file')
            return redirect('/switching/export_csswitch/')

        if 'send_csswitch' in request.POST:
            messages.info(request, 'Send CS switch file')
            return redirect('/switching/send_csswitch/')

        if 'export_rrswitch' in request.POST:
            messages.info(request, 'Export RR switch file')
            return redirect('/switching/export_rrswitch/')

        if 'send_rrswitch' in request.POST:
            messages.info(request, 'Send RR switch file')
            return redirect('/switching/send_rrswitch/')


    context = {
        'form': form,
        'switch_files': switch_files,
        'rgst_files': rgst_files,
        'switch_nt':switch_nt,
        'switch_an':switch_an,
        'switch_nw':switch_nw,
        'switch_aw':switch_aw,
        'switch_ac':switch_ac,
        'switch_cs':switch_cs,
        'switch_rr':switch_rr,

    }


    return render(request, 'switching/home.html', context)

# EXPORT VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def export_ntswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.NTSwitch.objects.all()
            all_fields = [f.name for f in switching.models.NTSwitch._meta.get_fields()]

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_answitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.ANSwitch.objects.all()
            all_fields = [f.name for f in switching.models.ANSwitch._meta.get_fields()]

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_nwswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.NWSwitch.objects.all()
            all_fields = [f.name for f in switching.models.NWSwitch._meta.get_fields()]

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_awswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.AWSwitch.objects.all()
            all_fields = [f.name for f in switching.models.AWSwitch._meta.get_fields()]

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_acswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.ACSwitch.objects.all()
            all_fields = [f.name for f in switching.models.ACSwitch._meta.get_fields()]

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_csswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.CSSwitchChannels.objects.all()

            all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in switching.models.CSSwitchInstallation._meta.get_fields()][2:]
            all_fields.extend(['meter_serial_id__' + f.name for f in switching.models.CSSwitchComponent._meta.get_fields()][3:])
            all_fields.extend([f.name for f in switching.models.CSSwitchChannels._meta.get_fields()][2:])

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def export_rrswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.RRSwitchChannels.objects.all()

            all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in switching.models.RRSwitchInstallation._meta.get_fields()][2:]
            all_fields.extend(['meter_serial_id__' + f.name for f in switching.models.RRSwitchComponent._meta.get_fields()][3:])
            all_fields.extend([f.name for f in switching.models.RRSwitchChannels._meta.get_fields()][2:])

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

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/export.html', context)


# SEND VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def send_ntswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.NTSwitch.objects.all()
            all_fields = [f.name for f in switching.models.NTSwitch._meta.get_fields()]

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
            messages.success(request, "Sent file: " + s_filename)
            switching.models.NTSwitch.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_answitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.ANSwitch.objects.all()
            all_fields = [f.name for f in switching.models.ANSwitch._meta.get_fields()]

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
            messages.success(request, "File sent: " + s_filename)
            switching.models.ANSwitch.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_nwswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.NWSwitch.objects.all()
            all_fields = [f.name for f in switching.models.NWSwitch._meta.get_fields()]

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
            messages.success(request, "File sent: " + s_filename)
            switching.models.NWSwitch.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_awswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.AWSwitch.objects.all()
            all_fields = [f.name for f in switching.models.AWSwitch._meta.get_fields()]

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
            messages.success(request, "File sent: " + s_filename)
            switching.models.AWSwitch.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_acswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.ACSwitch.objects.all()
            all_fields = [f.name for f in switching.models.ACSwitch._meta.get_fields()]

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
            messages.success(request, "File sent: " + s_filename)
            switching.models.ACSwitch.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_csswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.CSSwitchChannels.objects.all()

            all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in switching.models.CSSwitchInstallation._meta.get_fields()][2:]
            all_fields.extend(['meter_serial_id__' + f.name for f in switching.models.CSSwitchComponent._meta.get_fields()][3:])
            all_fields.extend([f.name for f in switching.models.CSSwitchChannels._meta.get_fields()][2:])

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
            upload(data=data,
                    s_filename=s_filename,
                    host=host_rgst,
                    user=user_rgst,
                    pw=pw_rgst,
                    port=port_rgst,                  
                    sftp_dir='toreg'
                    )
            messages.success(request, "File sent: " + s_filename)
            switching.models.CSSwitchInstallation.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def send_rrswitch(request):
            
    if request.method=='POST':

        form = CommentBox(request.POST)

        if form.is_valid():

            # Initial setup of data
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.RRSwitchChannels.objects.all()

            all_fields = ['meter_serial_id__meter_installation_id__' + f.name for f in switching.models.RRSwitchInstallation._meta.get_fields()][2:]
            all_fields.extend(['meter_serial_id__' + f.name for f in switching.models.RRSwitchComponent._meta.get_fields()][3:])
            all_fields.extend([f.name for f in switching.models.RRSwitchChannels._meta.get_fields()][2:])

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
            upload(data=data,
                    s_filename=s_filename,
                    host=host_rgst,
                    user=user_rgst,
                    pw=pw_rgst,
                    port=port_rgst,                  
                    sftp_dir='toreg'
                    )
            messages.success(request, "File sent: " + s_filename)
            switching.models.RRSwitchInstallation.objects.all().delete()
            return redirect('/switching/')

    form = CommentBox()

    context = {
        "form":form
    }

    return render(request, 'switching/send.html', context)


# UPDATE VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def updateNTSwitch(request, pk):

    switch_object = NTSwitch.objects.get(id=pk)
    form = NTSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = NTSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updateANSwitch(request, pk):

    switch_object = ANSwitch.objects.get(id=pk)
    form = ANSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = ANSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updateNWSwitch(request, pk):

    switch_object = NWSwitch.objects.get(id=pk)
    form = NWSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = NWSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updateAWSwitch(request, pk):

    switch_object = AWSwitch.objects.get(id=pk)
    form = AWSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = AWSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updateACSwitch(request, pk):

    switch_object = ACSwitch.objects.get(id=pk)
    form = ACSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = ACSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@method_decorator(decorators, name='dispatch')
class EditCSSwitchView(UpdateView):

    model = CSSwitchInstallation
    fields = '__all__'

    def get_template_names(self):

        return ['switching/csswitchcomponent_form.html']

    def get_form_class(self):

        return nestedformset_factory(
            CSSwitchInstallation,
            CSSwitchComponent,
            nested_formset=inlineformset_factory(
                CSSwitchComponent,
                CSSwitchChannels,
                fields = '__all__',
                extra=1,
            ),
            extra=1,
            widgets={'last_read_date' : DateInput()}
        )

    def get_success_url(self):

        return reverse('switching_home')

@method_decorator(decorators, name='dispatch')
class EditRRSwitchView(UpdateView):

    model = RRSwitchInstallation
    fields = '__all__'

    def get_template_names(self):

        return ['switching/rrswitchcomponent_form.html']

    def get_form_class(self):

        return nestedformset_factory(
            RRSwitchInstallation,
            RRSwitchComponent,
            nested_formset=inlineformset_factory(
                RRSwitchComponent,
                RRSwitchChannels,
                fields = '__all__',
                extra=1,
            ),
            extra=1,
            widgets={'last_read_date' : DateInput()}
        )

    def get_success_url(self):

        return reverse('switching_home')



# DELETE VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def deleteNTSwitch(request, pk):
    url_name = 'delete_ntswitch'
    switch_object = NTSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def deleteANSwitch(request, pk):
    url_name = 'delete_answitch'
    switch_object = ANSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)


@login_required
@allowed_users(allowed_roles=['admin'])
def deleteNWSwitch(request, pk):
    url_name = 'delete_nwswitch'
    switch_object = NWSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def deleteAWSwitch(request, pk):
    url_name = 'delete_awswitch'
    switch_object = AWSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def deleteACSwitch(request, pk):
    url_name = 'delete_acswitch'
    switch_object = ACSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def deleteCSSwitch(request, pk):
    url_name = 'delete_csswitch'
    switch_object = CSSwitchInstallation.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def deleteRRSwitch(request, pk):
    url_name = 'delete_rrswitch'
    switch_object = RRSwitchInstallation.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        messages.info(request, 'Switch file deleted')
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)


# CREATE VIEWS
@login_required
@allowed_users(allowed_roles=['admin'])
def createNTSwitch(request):
    form = NTSwitchForm(initial={
            'transfer_date': datetime.now().date
            })

    if request.method == 'POST':
        form = NTSwitchForm(request.POST)

        if form.is_valid():
            
            icp_entry = form.cleaned_data['icp_identifier']
            
            t_end = time.time() + 60 * 1
            while True and (time.time() < t_end):
                result, customerCategory, propertyname, data = validateICPAsCustomer(id=icp_entry)
                if 'Code' in data:
                    if data['Code']==500:
                        continue
                    else: break
                else: break

            if result=='CanSupply':
                messages.success(request, 'Switch file created')
            elif result=='CannotSupply':
                messages.warning(request, "Doesn't meet our requirements to be our customer. Please confirm ICP details.")
            elif result=='ValidationFailed':
                messages.warning(request, 'Failed Registry validation. Please check ICP details before sending.')

            form.save()

            return redirect('/switching/')
    
    return render(request, 'switching/form.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def createANSwitch(request, pk):
    if pk!='':
        switch_object = SwitchNotifications.objects.get(id=pk)
        icp_identifier = switch_object.icp_identifier
        form = ANSwitchForm(initial={
            'icp_identifier': icp_identifier,
            'transfer_date': datetime.now().date
            })
    else:
        form = ANSwitchForm()

    if request.method == 'POST':
        form = ANSwitchForm(request.POST)

        if form.is_valid():
            messages.success(request, 'Switch file created')
            form.save()
            return redirect('/switching/')

    return render(request, 'switching/form.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def createNWSwitch(request, pk):
    if pk!='':
        switch_object = SwitchNotifications.objects.get(id=pk)
        icp_identifier = switch_object.icp_identifier
        form = NWSwitchForm(initial={'icp_identifier': icp_identifier})
    else:
        form = NWSwitchForm()

    if request.method == 'POST':
        form = NWSwitchForm(request.POST)

        if form.is_valid():
            messages.success(request, 'Switch file created')
            form.save()
            return redirect('/switching/')            
    
    return render(request, 'switching/form.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def createAWSwitch(request, pk):
    if pk!='':
        switch_object = SwitchNotifications.objects.get(id=pk)
        icp_identifier = switch_object.icp_identifier
        form = AWSwitchForm(initial={'icp_identifier': icp_identifier})
    else:
        form = AWSwitchForm()

    if request.method == 'POST':
        form = AWSwitchForm(request.POST)

        if form.is_valid():
            messages.success(request, 'Switch file created')
            form.save()
            return redirect('/switching/')

    return render(request, 'switching/form.html', {"form": form})

@login_required
@allowed_users(allowed_roles=['admin'])
def createACSwitch(request, pk):
    if pk!='':
        switch_object = SwitchNotifications.objects.get(id=pk)
        icp_identifier = switch_object.icp_identifier
        form = ACSwitchForm(initial={'icp_identifier': icp_identifier})
    else:
        form = ACSwitchForm()

    if request.method == 'POST':
        form = ACSwitchForm(request.POST)

        if form.is_valid():
            messages.success(request, 'Switch file created')
            form.save()
            return redirect('/switching/')
    
    return render(request, 'switching/form.html', {"form": form})

@method_decorator(decorators, name='dispatch')
class CreateCSSwitchView(CreateView):

    model = CSSwitchInstallation
    fields = '__all__'

    def get_success_url(self):
        # pk = self.request.session['initialID']
        # return reverse('delete_switchfile', kwargs={'pk': pk})
        return reverse('switching_home')

    def get_form(self):
        form = super(CreateCSSwitchView, self).get_form()
        form.fields['transfer_date'].widget = DateInput()
        return form

    def get_initial(self):
        try:
            initialID = get_object_or_404(SwitchNotifications, id=self.kwargs.get('pk')).icp_identifier
            # self.request.session['initialID'] = self.kwargs.get('pk')
        except:
            initialID = None

        return {
            'icp_identifier': initialID,
            'transfer_date': datetime.now().date
        }

@method_decorator(decorators, name='dispatch')
class CreateRRSwitchView(CreateView):

    model = RRSwitchInstallation
    fields = '__all__'

    def get_success_url(self):
        return reverse('switching_home')

    def get_form(self):
        form = super(CreateRRSwitchView, self).get_form()
        form.fields['transfer_date'].widget = DateInput()
        return form

    def get_initial(self):
        try:
            initialID = get_object_or_404(SwitchNotifications, id=self.kwargs.get('pk')).icp_identifier
        except:
            initialID = None

        return {
            'icp_identifier': initialID,
            'transfer_date': datetime.now().date
        }
