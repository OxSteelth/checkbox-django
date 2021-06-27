from django.shortcuts import render, redirect
from tablib import Dataset
from utils.resource import *
from django.contrib.auth.decorators import login_required
from django.contrib import messages

# Create your views here.
@login_required
def home(request):

    context = {
    }
    
    return render(request, 'utils/home.html', context)


@login_required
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

def updatepriceplancomponents(request):

    if request.method == 'POST':
        myfile = request.FILES['myfile']

        cols = [f.name for f in RetailPriceComponent._meta.get_fields()][2:]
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
            messages.info(request, result.totals)

        return redirect('/utils/')

    context = {

    }

    return render(request, 'utils/importview.html', context)


@login_required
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