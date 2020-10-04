from django.shortcuts import render, redirect

from switching.models import *
from .forms import *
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

# Dashboard View

@login_required
def home(request):

    switch_nt = switching.models.NTSwitch.objects.all().order_by('-transfer_date')
    switch_an = switching.models.ANSwitch.objects.all().order_by('-transfer_date')
    switch_nw = switching.models.NWSwitch.objects.all().order_by('-icp_identifier')
    switch_aw = switching.models.AWSwitch.objects.all().order_by('-icp_identifier')
    switch_ac = switching.models.ACSwitch.objects.all().order_by('-actual_transfer_date')
    switch_cs = switching.models.CSSwitch.objects.all().order_by('-transfer_date')
    switch_rr = switching.models.RRSwitch.objects.all().order_by('-transfer_date')

    form = CommentBox(request.POST)

    if request.method == 'POST':

        if form.is_valid() and (('export_ntswitch' in request.POST) or ('upload_ntswitch' in request.POST)):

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

            if 'upload_ntswitch' in request.POST:
            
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

        if form.is_valid() and (('export_answitch' in request.POST) or ('upload_answitch' in request.POST)):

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
            
            if 'upload_answitch' in request.POST:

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

        if form.is_valid() and (('export_nwswitch' in request.POST) or ('upload_nwswitch' in request.POST)):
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

            if 'upload_nwswitch' in request.POST:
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

        if form.is_valid() and (('export_awswitch' in request.POST) or ('upload_awswitch' in request.POST)):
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

            if 'upload_awswitch' in request.POST:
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

        if form.is_valid() and (('export_acswitch' in request.POST) or ('upload_acswitch' in request.POST)):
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
            
            if 'upload_acswitch' in request.POST:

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
        
        if form.is_valid() and (('export_csswitch' in request.POST) or ('upload_csswitch' in request.POST)):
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

            if 'upload_csswitch' in request.POST:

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

        if form.is_valid() and (('export_rrswitch' in request.POST) or ('upload_rrswitch' in request.POST)):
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

            if 'upload_rrswitch' in request.POST:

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
        'switch_nt':switch_nt,
        'switch_an':switch_an,
        'switch_nw':switch_nw,
        'switch_aw':switch_aw,
        'switch_ac':switch_ac,
        'switch_cs':switch_cs,
        'switch_rr':switch_rr,

    }


    return render(request, 'switching/home.html', context)


# UPDATE VIEWS

@login_required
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

@login_required
def updateCSSwitch(request, pk):

    switch_object = CSSwitch.objects.get(id=pk)
    form = CSSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = CSSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)

@login_required
def updateRRSwitch(request, pk):

    switch_object = RRSwitch.objects.get(id=pk)
    form = RRSwitchForm(instance=switch_object)

    if request.method == 'POST':
        form = RRSwitchForm(request.POST, instance=switch_object)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    context = {"form": form}

    return render(request, 'switching/form.html', context)



# DELETE VIEWS

@login_required
def deleteNTSwitch(request, pk):
    url_name = 'delete_ntswitch'
    switch_object = NTSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
def deleteANSwitch(request, pk):
    url_name = 'delete_answitch'
    switch_object = ANSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)
    
@login_required
def deleteNWSwitch(request, pk):
    url_name = 'delete_nwswitch'
    switch_object = NWSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
def deleteAWSwitch(request, pk):
    url_name = 'delete_awswitch'
    switch_object = AWSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
def deleteACSwitch(request, pk):
    url_name = 'delete_acswitch'
    switch_object = ACSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
def deleteCSSwitch(request, pk):
    url_name = 'delete_csswitch'
    switch_object = CSSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)

@login_required
def deleteRRSwitch(request, pk):
    url_name = 'delete_rrswitch'
    switch_object = RRSwitch.objects.get(id=pk)

    if request.method == "POST":
        switch_object.delete()
        return redirect('/switching/')
    
    context = {
        'switch_object':switch_object,
        'url_name':url_name,}

    return render(request, 'switching/delete.html', context)


# CREATE VIEWS

@login_required
def createNTSwitch(request):
    if request.method == 'POST':
        form = NTSwitchForm(request.POST)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    form = NTSwitchForm()
    return render(request, 'switching/form.html', {"form": form})


@login_required
def createANSwitch(request):
    if request.method == 'POST':
        form = ANSwitchForm(request.POST)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    form = ANSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def createNWSwitch(request):
    if request.method == 'POST':
        form = NWSwitchForm(request.POST)

        if form.is_valid():

            form.save()
            return redirect('/switching/')            

    form = NWSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def createAWSwitch(request):
    if request.method == 'POST':
        form = AWSwitchForm(request.POST)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    form = AWSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def createACSwitch(request):
    if request.method == 'POST':
        form = ACSwitchForm(request.POST)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    form = ACSwitchForm()
    return render(request, 'switching/form.html', {"form": form})

@login_required
def createCSSwitch(request):

    if request.method == 'POST':
        form = CSSwitchForm(request.POST)
        
        if form.is_valid():

            form.save()
            return redirect('/switching/')

    form = CSSwitchForm()
    return render(request, 'switching/form.html', {'form':form})

@login_required
def createRRSwitch(request):

    if request.method == 'POST':
        form = RRSwitchForm(request.POST)

        if form.is_valid():

            form.save()
            return redirect('/switching/')

    form = RRSwitchForm()
    return render(request, 'switching/form.html', {'form':form})