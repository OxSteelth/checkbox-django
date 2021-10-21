from django.shortcuts import render, redirect
from tablib import Dataset
from utils.resource import *
from utils.inputs.xerorequests import *
from django.contrib.auth.decorators import login_required
from personal.decorators import allowed_users
from django.contrib import messages
from django.utils.safestring import mark_safe


# Create your views here.