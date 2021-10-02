from django.shortcuts import render, redirect
from tablib import Dataset
from utils.resource import *
from utils.inputs.xerorequests import *
from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from django.contrib import messages
from django.utils.safestring import mark_safe


# Create your views here.
@login_required
@allowed_users(allowed_roles=['admin'])
def home(request):

    context = {
    }
    
    return render(request, 'utils/home.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updatepriceplans(request):

    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in RetailPricePlan._meta.get_fields()][3:]
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)

        resource_obj = RetailPricePlanResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
            messages.info(request, result.totals)

        return redirect('/utils/')

    context = {

    }

    return render(request, 'utils/importview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def updatepriceplancomponents(request):

    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in RetailPriceComponent._meta.get_fields()]
        cols.remove('id')
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)
      
        resource_obj = RetailPriceComponentResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)
        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
        
            try:
                # only updates item codes that are new or updated 
                ls = [i.object_id for i in result.rows if (i.import_type=='new' or i.import_type=='update')]
                ls = [RetailPriceComponent.objects.get(id=x).item_code for x in ls]

                if ls:
                    json_result = XeroRequestsUpdateItems(ls)
                    print(ls, json_result)

            except AttributeError as e:
                print("Error", e)
            
            messages.info(request, mark_safe(', <br/>'.join('{}: {}'.format(key, val) for key, val in result.totals.items())))

        return redirect('/utils/')

    context = {

    }

    return render(request, 'utils/importview.html', context)

@login_required
@allowed_users(allowed_roles=['admin'])
def update_nsp_table(request):
    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in NetworkSupplyPoints._meta.get_fields()][1:]
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)

        resource_obj = NetworkSupplyPointsResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
            messages.info(request, result.totals)

        return redirect('/utils/')

    return render(request, 'utils/importview.html')

@login_required
@allowed_users(allowed_roles=['admin'])
def update_loss_category_codes(request):
    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in LossCategoryCodes._meta.get_fields()][1:]
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)

        resource_obj = LossCategoryCodesResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
            messages.info(request, result.totals)

        return redirect('/utils/')

    return render(request, 'utils/importview.html')


@login_required
@allowed_users(allowed_roles=['admin'])
def update_network_categories(request):
    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in NetworkPricingCategory._meta.get_fields()][3:]
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)

        resource_obj = NetworkPricingCategoryResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
            messages.info(request, result.totals)

        return redirect('/utils/')

    return render(request, 'utils/importview.html')

@login_required
@allowed_users(allowed_roles=['admin'])
def update_network_components(request):
    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in NetworkPricingComponent._meta.get_fields()][1:]
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)
        
        resource_obj = NetworkPricingComponentResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True, collect_failed_rows=True)

        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
            messages.info(request, result.totals)

        return redirect('/utils/')

    return render(request, 'utils/importview.html')


@login_required
@allowed_users(allowed_roles=['admin'])
def update_register_content_codes(request):
    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in RegisterContentCodes._meta.get_fields()][1:]
        data, imported_data = Dataset(headers=cols), Dataset()
        imported_data = imported_data.load(myfile.read().decode(), format='csv')
        data.extend(imported_data)

        resource_obj = RegisterContentCodesResource()
        result = resource_obj.import_data(data, dry_run=True, raise_errors=True, use_transactions=True)

        errors = [result.has_validation_errors(), result.has_errors()]
        if any(errors):
            print("Error", result.invalid_rows)

        else:
            result = resource_obj.import_data(data, dry_run=False, use_transactions=True)
            messages.info(request, result.totals)

        return redirect('/utils/')

    return render(request, 'utils/importview.html')