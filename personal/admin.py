from django.contrib import admin
from .models import *
from import_export.admin import ImportExportActionModelAdmin

# Register your models here.
@admin.register(NewCustomerSignUp)
class NewCustomerSignUpAdmin(ImportExportActionModelAdmin):
    list_display = ('firstname', 'lastname', 'email',
    'icp_identifier', 'address', 'switch_type', 'proposed_transfer_date')
    date_hierarchy = 'proposed_transfer_date'
    list_filter = ('switch_type',)