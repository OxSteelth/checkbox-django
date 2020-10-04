from django.shortcuts import render, redirect
from sqlalchemy import create_engine
from django.conf import settings

from django.contrib.auth.decorators import login_required







# Create your views here.
@login_required
def index(request):


    return render(request, 'customers/home.html')
