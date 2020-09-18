from django.shortcuts import render, redirect
from .models import HHR, HHREODL, RR
from utils.data import file_hhr, file_rr, delete_file
from utils.data import get_data
from sqlalchemy import create_engine
from django.conf import settings

from .resource import HHRResource, HHREODLResource, RRResource
from tablib import Dataset

from django.contrib.auth.decorators import login_required

# Validation on data when recieving could include:
    # missing data
    # unexpected zeros
    # negative values
    # differences to previous or expected flow patterns
    # midnight reads that are not monotonic increasing
    # and inconsistency between the difference between midnight reads and the sum of the day's trading periods

# Create your views here.
@login_required
def metdata(request):

    if request.method =='POST':
        
        if ('meterreports' in request.POST):
            ls_assets = []
            ls_deployment = []
            ls_events = []
            ls_eventservices = []
            ls_loadprofile = []
            ls_reads = []

            try:
                ls_assets = get_data(ls_assets, remotepath='/OUT/Assets', key='mep')
                ls_deployment = get_data(ls_deployment, remotepath='/OUT/Deployment', key='mep')
                ls_events = get_data(ls_events, remotepath='/OUT/Events', key='mep')
                ls_eventservices = get_data(ls_eventservices, remotepath='/OUT/EventServices', key='mep')
                ls_loadprofile = get_data(ls_loadprofile, remotepath='/OUT/LoadProfile', key='mep')
                ls_reads = get_data(ls_reads, remotepath='/OUT/Reads', key='mep')

                files = len(ls_assets) + len(ls_deployment) + len(ls_events) + len(ls_eventservices) + len(ls_loadprofile) + len(ls_reads)
                print(str(files) + ' files have been added')
                
                ls = [ls_assets, ls_deployment, ls_events, ls_eventservices, ls_loadprofile, ls_reads]
                if ls:
                    for i in ls:
                        for ts, file, remotepath in i:
                            delete_file(remotepath)

            except Exception as e:
                print('Failed to process', e)

        if ('rawmeterdata' in request.POST):

            ls_hhr = []
            ls_rr = []
            
            ls_hhr = get_data(ls_hhr, remotepath='/OUT/HHR', key='rawdata')
            ls_rr = get_data(ls_rr, remotepath='/OUT/RR', key='rawdata')
            files = len(ls_hhr) + len(ls_rr)
            print(str(files) + ' files have been added')

            # Load in HHR files
            if len(ls_hhr)!=0:
                db_hhr = HHR.objects.model._meta.db_table
                db_hhreodl = HHREODL.objects.model._meta.db_table
                
                cols_hhr = [f.name for f in HHR._meta.get_fields()][1:]
                cols_hhr.insert(0,'id')
                cols_hhreodl = [f.name for f in HHREODL._meta.get_fields()][1:]
                cols_hhreodl.insert(0,'id')

                data = Dataset(headers=cols_hhr)
                data_eodl = Dataset(headers=cols_hhreodl)

                for ts, file, remotepath in ls_hhr:
                    df, df_eodl, file_type = file_hhr(file, bucket='3tcompany', key='rawdata')

                    print('File type ', file_type)
                    # creating a 'id' column in csv table for import
                    df.insert(0, 'id', value='')
                    df_eodl.insert(0, 'id', value='')

                    data.extend(df.to_records(index=False))
                    data_eodl.extend(df_eodl.to_records(index=False))

                    # Upload HHR data
                    resource_hhr = HHRResource()
                    resource_hhreodl = HHREODLResource()

                    result_hhr = resource_hhr.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)
                    result_hhreodl = resource_hhreodl.import_data(data_eodl, dry_run=True, raise_errors=True, use_transactions=True)
                    result = [result_hhr.has_validation_errors(), result_hhr.has_errors(), result_hhreodl.has_validation_errors(), result_hhreodl.has_errors()]

                    if any(result):
                        print("Error", result_hhr.invalid_rows)
                        print("Error", result_hhreodl.invalid_rows)
                    else:
                        result_hhr = resource_hhr.import_data(data, dry_run=False, use_transactions=True)
                        result_hhreodl = resource_hhreodl.import_data(data_eodl, dry_run=False, use_transactions=True)
                        delete_file(remotepath)
                        print("Import successful", result_hhr, result_hhreodl)

                        for row in result_hhr:
                            print(row.object_id, row.import_type)


            # Load in Register Read files
            if len(ls_rr)!=0:
                db_rr = RR.objects.model._meta.db_table
                cols_rr = [f.name for f in RR._meta.get_fields()][1:]
                cols_rr.insert(0,'id')

                data = Dataset(headers=cols_rr)

                for ts, file, remotepath in ls_rr:

                    df_rr = file_rr(file, bucket='3tcompany', key='rawdata')
                    print('File type ', df_rr.iloc[:,1].values)
                    df_rr = df_rr.iloc[:,12:]
                    df_rr.insert(0, 'id', value='')
                    
                    data.extend(df_rr.to_records(index=False))
                    
                    resource = RRResource()
                    result = resource.import_data(data, dry_run=True, raise_errors=True)

                    if result.has_validation_errors() or result.has_errors():
                        print("error", result.invalid_rows)
                    else:
                        result_rr = resource.import_data(data, dry_run=False)
                        delete_file(remotepath)
                        print("Import successful", result_rr)

    return render(request, 'customers/home.html')


