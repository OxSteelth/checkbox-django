from django.shortcuts import render, redirect
from django.contrib import messages

from django.contrib.auth.decorators import login_required
from customers.models import *
from customers.resource import *
from customers.forms import *
from utils.inputs.xerorequests import *

