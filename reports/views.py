from django.shortcuts import render
from django.forms import modelformset_factory
from .models import IcpQuery
import pandas as pd
import utils.registry
import utils.credentials

from django.contrib.auth.decorators import login_required

# Create your views here.

@login_required
def index(request):
    return render(request, 'reports/home.html')

@login_required
def IcpQueryForm(request):

    table_content=""
    IcpQueryFormset = modelformset_factory(IcpQuery, fields=('icp_identifier',))

    if request.method=='POST' and ('save' in request.POST):
        form = IcpQueryFormset(request.POST)
        instances = form.save()
        
    if request.method=='POST' and ('upload' in request.POST):
        form = IcpQueryFormset(request.POST)
        qs = IcpQuery.objects.all().values()
        df = pd.DataFrame(qs)
        s_filename, r_filename = utils.registry.rq_icplist_send(df=df,
            user_reference='List these ICPs',
            host=utils.credentials.host_registry,
            user=utils.credentials.user_registry,
            pw=utils.credentials.pw_registry,
            port=utils.credentials.port_registry,
            address='Y'
            )
        # print(r_filename)
        ls_eiepin, ls_fromreg, ls_reject, ls_processed = utils.registry.retrieve(r_filename)
        df = utils.registry.process_icplist(r_filename)
        
        cols = [1,7,9,28,29,30,32,33,34,39,40,41,42,43,44,45,49,53,54,55,56,57,58,59,60,63]
        col_names=[
            'icp_identifier',
            'network',
            'reconciliation_type',
            'trader',
            'profile',
            'anzsic',
            'submission_type_hhr',
            'submission_type_nhh',
            'unm_flag',
            'mep',
            'highest_metering_category',
            'meter_type_hhr',
            'meter_type_nhh',
            'meter_type_pp',
            'ami_flag',
            'meter_channel_count',
            'icp_status',
            'physical_address_unit',
            'physical_address_number',
            'physical_address_region',
            'physical_address_street',
            'physical_address_suburb',
            'physical_address_town',
            'physical_address_postcode',
            'address_property_name',
            'address_user_reference'            
        ]
        df = df.iloc[:,cols]
        df.columns=col_names
        df = df.T

        table_content = df.to_html()

    form = IcpQueryFormset()
    context = {'form':form, 'table_content':table_content}
    return render(request, 'reports/form.html', context)