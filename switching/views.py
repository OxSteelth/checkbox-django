from django.shortcuts import render
from .forms import NTSwitchForm, ANSwitchForm, NWSwitchForm, AWSwitchForm, ACSwitchForm, CSSwitchForm, RRSwitchForm
import switching.models
from django import forms 

import utils.registry
import utils.credentials

import pandas as pd
import json

from django.http import HttpResponse
import csv
from datetime import date, datetime

from django.contrib.auth.decorators import login_required

# START OF CLASSES AND FUNCTIONS
class CommentBox(forms.Form):
    comment = forms.CharField(max_length=32, strip=True, required=False, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter any comments.'}),
        label='')

@login_required
def home(request):

    form = CommentBox(request.POST)

    if request.method == 'POST':

        if form.is_valid() and (('export_ntswitch' in request.POST) or ('ntswitch' in request.POST)):

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.NTSwitch.objects.all()
            all_fields = [f.name for f in switching.models.NTSwitch._meta.get_fields()]

            if 'export_ntswitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHNT' + '.csv'

                return response

            if 'ntswitch' in request.POST:
            
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)
                
                df = utils.registry.s_switchnt(df=df, trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHNT', data=df, ref=str(ref))

                s_filename = 'NT' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')

                utils.registry.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,                  
                    sftp_dir='toreg'
                    )
                print(s_filename, r_filename)
                switching.models.NTSwitch.objects.all().delete()
                print("Data is VALID, and has been uploaded")

                form = CommentBox()

        if form.is_valid() and (('export_answitch' in request.POST) or ('answitch' in request.POST)):

            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.ANSwitch.objects.all()
            all_fields = [f.name for f in switching.models.ANSwitch._meta.get_fields()]

            if 'export_answitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHAN' + '.csv'

                return response
            
            if 'answitch' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = utils.registry.s_switchan(df=df, trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHAN', data=df, ref=str(ref))

                s_filename = 'AN' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')

                utils.registry.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,
                    sftp_dir='toreg'
                    )
                print(s_filename, r_filename)
                switching.models.ANSwitch.objects.all().delete()
                print("FORM IS VALID, UPLOADED")

                form = CommentBox()

        if form.is_valid() and (('export_nwswitch' in request.POST) or ('nwswitch' in request.POST)):
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.NWSwitch.objects.all()
            all_fields = [f.name for f in switching.models.NWSwitch._meta.get_fields()]

            if 'export_nwswitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHNW' + '.csv'

                return response

            if 'nwswitch' in request.POST:
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = utils.registry.s_switchnw(df=df,trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHNW', data=df, ref=str(ref))

                s_filename = 'NW' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')
                
                utils.registry.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,
                    sftp_dir='toreg'
                    )
                print(s_filename, r_filename)
                switching.models.NWSwitch.objects.all().delete()
                print("FORM IS VALID, UPLOADED")

                form = CommentBox()

        if form.is_valid() and (('export_awswitch' in request.POST) or ('awswitch' in request.POST)):
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.AWSwitch.objects.all()
            all_fields = [f.name for f in switching.models.AWSwitch._meta.get_fields()]

            if 'export_awswitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHAW' + '.csv'

                return response

            if 'awswitch' in request.POST:
                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = utils.registry.s_switchaw(df=df, trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHAW', data=df, ref=str(ref))

                s_filename = 'AW' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')

                utils.registry.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,                
                    sftp_dir='toreg'
                )
                print(s_filename, r_filename)
                switching.models.AWSwitch.objects.all().delete()
                print("FORM IS VALID, UPLOADED")

                form = CommentBox()

        if form.is_valid() and (('export_acswitch' in request.POST) or ('acswitch' in request.POST)):
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.ACSwitch.objects.all()
            all_fields = [f.name for f in switching.models.ACSwitch._meta.get_fields()]

            if 'export_acswitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHAC' + '.csv'

                return response
            
            if 'acswitch' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = utils.registry.s_switchac(df=df, trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHAC', data=df, ref=str(ref))
                
                s_filename = 'AC' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')

                utils.registry.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,
                    sftp_dir='toreg'
                    )
                print(s_filename, r_filename)
                switching.models.ACSwitch.objects.all().delete()
                print("FORM IS VALID, UPLOADED")

                form = CommentBox()
        
        if form.is_valid() and (('export_csswitch' in request.POST) or ('csswitch' in request.POST)):
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.CSSwitch.objects.all()
            all_fields = [f.name for f in switching.models.CSSwitch._meta.get_fields()]

            if 'export_csswitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHCS' + '.csv'

                return response

            if 'csswitch' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df.insert(6, 'meter_installation_id_1', df['meter_installation_id'].values.tolist(), allow_duplicates=True)
                df.insert(10, 'meter_installation_id_2', df['meter_installation_id'].values.tolist(), allow_duplicates=True)
                df.insert(11, 'meter_serial_id_1', df['meter_serial_id'].values.tolist(), allow_duplicates=True)

                df = utils.registry.s_switchcs(df=df, trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHCS', data=df, ref=str(ref))

                s_filename = 'CS' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')

                utils.registry.upload(data=data,
                    s_filename=s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,
                    sftp_dir='toreg'
                    )
                print(s_filename, r_filename)
                switching.models.CSSwitch.objects.all().delete()
                print("FORM IS VALID, UPLOADED")

                form = CommentBox()

        if form.is_valid() and (('export_rrswitch' in request.POST) or ('rrswitch' in request.POST)):
            cd = form.cleaned_data
            ref = cd.get('comment')

            qs = switching.models.RRSwitch.objects.all()
            all_fields = [f.name for f in switching.models.RRSwitch._meta.get_fields()]

            if 'export_rrswitch' in request.POST:

                response = HttpResponse(content_type='text/csv')

                writer = csv.writer(response)
                writer.writerow(all_fields[1:])

                qs = qs.values_list(*all_fields[1:])

                for entry in qs:
                    writer.writerow(entry)

                ts = datetime.now()

                filename = "ExportFile" + "_" + ts.strftime("%Y%m%d") + '_' + ts.strftime('%H%M%S')

                response['Content-Disposition'] = 'attachment; filename='+ filename + '_' + 'RQSWITCHRR' + '.csv'

                return response

            if 'rrswitch' in request.POST:

                qs = qs.values(*all_fields[1:])      # note * unpacks arguements from list, ** unpacks a dict
                df = pd.DataFrame(list(qs), dtype=str)

                df = utils.registry.s_switchrr(df=df, trader=utils.credentials.trader)
                data, ts = utils.registry.add_header(trader=utils.credentials.trader, process_identifier='RQSWITCHRR', data=df, ref=str(ref))

                s_filename = 'RR' + ts.strftime("%Y%m%d") + ts.strftime('%H%M%S') + '.txt'
                r_filename = s_filename.replace('.txt', '.ack')

                utils.registry.upload(data=data,
                    s_filename= s_filename,
                    host=utils.credentials.host_registry,
                    user=utils.credentials.user_registry,
                    pw=utils.credentials.pw_registry,
                    port=utils.credentials.port_registry,
                    sftp_dir='toreg'
                    )
                print(s_filename, r_filename)
                switching.models.RRSwitch.objects.all().delete()
                print("FORM IS VALID, UPLOADED")

                form = CommentBox()


    context = {
        "form": form,
    }


    return render(request, 'switching/home.html', context)



@login_required
def NTSwitchReq(request):
    if request.method == 'POST':
        form = NTSwitchForm(request.POST)

        if form.is_valid():
            # df = pd.DataFrame.from_dict(form.cleaned_data, orient='index', dtype=str).T
            form.save()

    form = NTSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def ANSwitchReq(request):
    if request.method == 'POST':
        form = ANSwitchForm(request.POST)

        if form.is_valid():

            form.save()

    form = ANSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def NWSwitchReq(request):
    if request.method == 'POST':
        form = NWSwitchForm(request.POST)

        if form.is_valid():

            form.save()

    form = NWSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def AWSwitchReq(request):
    if request.method == 'POST':
        form = AWSwitchForm(request.POST)

        if form.is_valid():

            form.save()

    form = AWSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def ACSwitchReq(request):
    if request.method == 'POST':
        form = ACSwitchForm(request.POST)

        if form.is_valid():

            form.save()

    form = ACSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def CSSwitchReq(request):

    if request.method == 'POST':
        form = CSSwitchForm(request.POST)
        
        if form.is_valid():

            form.save()

    form = CSSwitchForm()
    return render(request, 'switching/form.html', {'form':form})

@login_required
def RRSwitchReq(request):

    if request.method == 'POST':
        form = RRSwitchForm(request.POST)

        if form.is_valid():

            form.save()

    form = RRSwitchForm()
    return render(request, 'switching/form.html', {'form':form})