from django.shortcuts import render

# Create your views here.
def index(request):
    return render(request, 'personal/home.html')

# basic html page for generic content pages
def prices(request):
    return render(request, 'personal/prices.html')

def legals(request):
    return render(request, 'personal/legals.html')

def terms(request):
    return render(request, 'personal/terms.html')

def privacy(request):
    return render(request, 'personal/privacy.html')

def contact(request):
    return render(request, 'personal/basic.html', {'content':['If you would like to contact us, please email us at', 'info@3tcompany.co.nz']})

