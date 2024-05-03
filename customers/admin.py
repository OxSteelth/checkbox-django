from django.contrib import admin
from django.db.models import Sum, Q
from django.db.models.functions import TruncDate
from .models import *
from customers.resource import *
from .forms import *
from reconciliation.tasks import raise_invoices
from reversion.admin import VersionAdmin
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportActionModelAdmin
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages
import pytz
from django import forms
from django.urls import path
from utils.inputs.aws import download_single_from_s3, download_multiple_from_s3
from utils.inputs.credentials import bucket
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.admin import SimpleListFilter

class InputField(forms.Form):
    meter_serial_number = forms.CharField(max_length=25, required=False)
    logical_channel = forms.CharField(max_length=16, required=False)
    channel_number = forms.DecimalField(max_digits=3, decimal_places=0, required=False)     # must contain leading zeros
    rcc_period = forms.CharField(max_length=20, required=False)
    energy_flow_direction = forms.ChoiceField(choices=[('E', 'Export'),('I', 'Import')], initial='E', required=False)
    consumption_value = forms.DecimalField(max_digits=12, decimal_places=4, required=False, label='Consumption Value KWH', help_text='Default value to use for consumption')
    uom = forms.ChoiceField(choices=UOM_CHOICES, initial='KWH', required=False)

class CustomerNameFilter(SimpleListFilter):
    title = "Customer name filter"  # a label for our filter
    parameter_name = "customer__email"  # you can put anything here

    def lookups(self, request, model_admin):
        # This is where you create filter options; we have two:
        ls_names = list(Customers.objects.all().values_list('customer_profile__customer_name', 'customer_profile__customer_no'))
        ls_names = [(i + '_' + j , i + ' (' + j + ')') for i,j in ls_names]
        ls_names = list(dict.fromkeys(ls_names))
        return ls_names

    def queryset(self, request, queryset):
        # This is where you process parameters selected by use via filter options:
        if not self.value():
            return queryset
        if self.value():
            print(self.value())
            # Get customers with first and last name match
            return queryset.distinct().filter(
                icp_identifier_id__customer_profile__customer_no=self.value().split('_')[1],
                icp_identifier_id__customer_profile__customer_name=self.value().split('_')[0])

class LiveOnlyFilter(SimpleListFilter):
    title = "Status"  # a label for our filter
    parameter_name = "customer__active"  # you can put anything here

    def lookups(self, request, model_admin):
        # This is where you create filter options; we have two:
        return (
            (True, ('Show active')),
            (False, ('Show inactive')),
        )

    def queryset(self, request, queryset):
        # This is where you process parameters selected by use via filter options:
        if not self.value():
            return queryset
        if self.value():
            return queryset.distinct().filter(
                customers__active=self.value(),
                )

# Register your models here.
@admin.register(CustomerProfile)
class CustomerProfileAdmin(VersionAdmin, ImportExportActionModelAdmin):
    readonly_fields=(
        'user',
        'customer_no',)
    fieldsets = (
        ('Customer Details',{
            'fields': (
                'customer_no',
                'user',
                'customer_name',
                ('customer_firstname',
                'customer_middlename',
                'customer_lastname'),
                'phone',
                'mobile',
                'email',)}),
        ('Billing Address',{
            'fields': (
                'billing_address_unit',
                'billing_address_number',
                'billing_address_street',
                'billing_address_suburb',
                'billing_address_region',
                'billing_address_postcode',
                )}),
    )
    list_display = (
        'status',
        'active_sites',
        'deactive_sites',
        'user',
        'customer_no',
        'customer_name',
        'customer_firstname',
        'customer_lastname',
        'billing_address_unit',
        'billing_address_number',
        'billing_address_street',
        'billing_address_suburb',
        )
    list_filter = (LiveOnlyFilter, 'billing_address_suburb','billing_address_region','user',)
    search_fields = ['user__username','customer_no','customer_name','customer_firstname','customer_middlename','customer_lastname','billing_address_number','billing_address_street','billing_address_suburb','billing_address_region',]
    actions = ImportExportActionModelAdmin.actions + ['invoice']

    def status(self,obj):
        qs = Customers.objects.filter(
            customer_profile=obj.id,
            active=True
            )
        if len(qs)>0:
            return True
        elif len(qs)==0:
            return False
    status.boolean = True
    status.short_description = 'Account'

    def active_sites(self,obj):
        qs = Customers.objects.filter(
            customer_profile=obj.id,
            active=True,
            )
        return len(qs)

    active_sites.short_description = 'Active #'

    def deactive_sites(self,obj):
        qs = Customers.objects.filter(
            customer_profile=obj.id,
            active=False,
            )
        return len(qs)

    deactive_sites.short_description = 'Inactive #'

    def invoice(self, request, queryset):

        form = BillingFormCustomers()

        if 'apply' in request.POST:

            form = BillingFormCustomers(request.POST)

            if form.is_valid():
                qs = Customers.objects.filter(customer_profile__customer_no__in=[i.customer_no for i in queryset]).values_list('icp_identifier', flat=True)
                icp_ls = list(qs)

                cd = form.cleaned_data

                # Prepare invoice import file
                cd = form.cleaned_data
                b_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                b_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

                try:
                    json_response = raise_invoices(month=b_month, year=b_year, icp=icp_ls)

                    if json_response['Status']=='OK':
                        messages.add_message(request, messages.SUCCESS, "Successfully added {} records to billing".format(len(json_response['Invoices'])))
                    else:
                        messages.add_message(request, messages.ERROR, str(json_response['Status']))
                except Exception as e:
                    messages.add_message(request, messages.ERROR, 'ERROR: No data exists, [{}]'.format(e))
                
                return redirect('/admin/customers/')

        context = self.admin_site.each_context(request)
        context.update({
                "form": form,
                "action_name": "invoice",
                "button_text": "Create Now",
                "objects": queryset,
                "title":"Draft Invoices",
        })

        return render(request, 'admin/confirm.html', context)
    
    invoice.short_description = "Raise draft invoices"

@admin.register(Customers)
class CustomersAdmin(VersionAdmin, ImportExportActionModelAdmin):
    resource_class = CustomersResource
    readonly_fields=(
        'address_unit',
        'address_number',
        'address_street',
        'address_suburb',
        'address_region',
        'address_postcode',
        'mep',
        'network',
        'price_category_code',
        'poc',
        'loss_category_code',
        'last_validated_at',)
    fieldsets = (
        ('Customer Details',{
            'fields': (
                'customer_profile',
                'anzsic',
                'medically_dependent_customer',
                'medical_restriction_type',
                'vulnerable_customer')}),
        ('Site Information', {
            'fields': (
                'icp_identifier',
                'address_unit',
                'address_number',
                'address_street',
                'address_suburb',
                ('address_region',
                'address_postcode'),
                'mep',
                'network',
                'price_category_code',
                'poc',
                'loss_category_code',
                'last_validated_at',
            ),
            'classes': ('collapse',),
        }),
        ('Site Details', {
            'fields': (
                'install_type',
                'ami_flag',
                'unm_flag',
                'submission_type',
                'rec_type',
                'highest_metering_category',
                'meter_channel_count',
                'customer_category',
                'profiles',
                'dedicated_nsp',
                'active',
                'start_date',
                'finalled_date',
            ),
            'classes': ('collapse',),
        })
    )
    list_display = (
        'active',
        'icp_identifier',
        'start_date',
        'customer_profile',
        'address_number',
        'address_street',
        'address_suburb',
        'price_category_code',
        'customer_category',
        'daily_export',
        )
    list_filter = ('active','customer_profile','address_suburb','address_town')
    search_fields = ['icp_identifier','poc__rgst_poc','customer_profile__customer_name','customer_profile__customer_firstname','customer_profile__customer_lastname','customer_profile__customer_no','price_category_code__price_category_code',]
    autocomplete_fields = ['customer_category','anzsic']
    date_hierarchy = 'start_date'
    actions = ImportExportActionModelAdmin.actions + ['send_email','invoice']

    # Code below doesn't work when object is saved using admin (eg KeyError)
    # def get_readonly_fields(self, request, obj=None):
    #     # self.readonly_fields + ('finalled_date',)
    #     if obj: # obj is None during the object creation, but set to the object being edited during an edit
    #         if obj.active:
    #             return self.readonly_fields + ('start_date',)
    #         elif not obj.active:
    #             return self.readonly_fields + ('finalled_date',)
    #     return self.readonly_fields

    def daily_export(self,obj):
        fields = ['from_datetime__date','energy_flow_direction']
        qs = HalfHourReads.objects.filter(icp_identifier=obj.id).values(*fields,)
        qs = qs.annotate(daily_value=Sum('consumption_value', filter=Q(energy_flow_direction='X',)))
        qs.latest('from_datetime__date')
        return qs.latest('from_datetime__date')['daily_value']

    daily_export.short_description = 'Daily Export KWH'

    def send_email(self, request, queryset):
        if None not in ([f.start_date for f in queryset]) and (False not in [f.active for f in queryset]):
            for f in queryset:
                if (f.active and f.start_date):
                    email = f.customer_profile.email
                    user = f.customer_profile.user
                    password = str(f.customer_profile.customer_no)[::-1].lower()      # set temporary password as reverse lower case account_no
                    replyto = 'info@tensor.co.nz'

                    try:
                        ctx = {
                            'firstname': f.customer_profile.customer_firstname,
                            'lastname': f.customer_profile.customer_lastname,
                            'icp': f.icp_identifier,
                            'customer_no': f.customer_profile.customer_no,
                            'user': user,
                            'network': dict(NETWORK_CODES)[f.network],
                            'password': password,
                            'start_date': f.start_date,
                            'urlhome': reverse('index'),
                            'urlterms': reverse('terms'),
                            'urlprivacy': reverse('privacy'),
                            'urloutages': reverse('outages'),
                            'replyto': replyto,
                            'customer': f,
                        }
                        message = get_template('customers/intro_mail.html').render(ctx)
                        msg = EmailMessage(
                            'Welcome to Tensor NZ',
                            message,
                            [],
                            [email],
                            [replyto,'9199665@bcc.hubspot.com'],
                            reply_to=[replyto],
                            headers={'Message-ID': 'CheckBox'},
                            )
                        msg.content_subtype = "html"  # Main content is now text/html
                        msg.send()

                    except BadHeaderError:
                        return HttpResponse('Invalid header found.')
            messages.add_message(request, messages.SUCCESS, "{} emails have been sent".format(len(queryset)))
        else:
            messages.add_message(request, messages.INFO, "Sorry, no emails could be sent. Start dates are missing and/or customers are inactive.")

        return redirect('/admin/customers/customers/')

    send_email.short_description = "Send induction email to customer(s)"

    def invoice(self, request, queryset):

        form = BillingFormCustomers()

        if 'apply' in request.POST:

            form = BillingFormCustomers(request.POST)

            if form.is_valid():

                cd = form.cleaned_data

                # Prepare invoice import file
                cd = form.cleaned_data
                b_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                b_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

                try:
                    json_response = raise_invoices(month=b_month, year=b_year, icp=[i.icp_identifier for i in queryset])

                    if json_response['Status']=='OK':
                        messages.add_message(request, messages.SUCCESS, "Successfully added {} records to billing".format(len(json_response['Invoices'])))
                    else:
                        messages.add_message(request, messages.ERROR, str(json_response['Status']))
                except Exception as e:
                    messages.add_message(request, messages.ERROR, 'ERROR: No data exists for {}, {} [{}]'.format(calendar.month_name[b_month][:3], b_year, e))

                return redirect('/admin/customers/')

        context = self.admin_site.each_context(request)
        context.update({
                "form": form,
                "action_name": "invoice",
                "button_text": "Create Now",
                "objects": queryset,
                "title":"Draft Invoices",
        })

        return render(request, 'admin/confirm.html', context)
    
    invoice.short_description = "Raise draft invoices"

    def save_model(self, request, obj, form, change):
        # Overrides the model admin form save() method to show custom messages
        response = validate_customer(id=obj.icp_identifier)
        result, failed_conditions, category, propertyname, data = response['outcome'], response['failed_conditions'], response['customer_category'], response['property_name'], response['data']
        return_failed = ', '.join(str(item).replace('_',' ').title() for item in failed_conditions)
        
        if result!='OK':
            messages.add_message(request, messages.ERROR, "Failed validation. Please check Registry for: {}".format(return_failed))

        return super().save_model(request, obj, form, change)


@admin.register(HalfHourReads)
class HalfHourReadsAdmin(ImportExportActionModelAdmin):
    resource_class = HalfHourReadsResource
    list_display = ('get_name','icp_identifier', 'meter_serial_number','channel_number','rcc_period','energy_flow_direction', 'from_datetime', 'interval_number','consumption_value','filename')
    date_hierarchy = 'from_datetime'
    list_filter = (CustomerNameFilter,'icp_identifier_id__mep','icp_identifier_id__active','reading_type','energy_flow_direction','rcc_period',)
    search_fields = [
        'icp_identifier_id__icp_identifier',
        'icp_identifier_id__poc__rgst_poc',
        'meter_serial_number',
        'rcc_period',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',
        'filepath',
        'filename',
        'icp_identifier_id__price_category_code__price_category_code',
        ]

    actions = ImportExportActionModelAdmin.actions + ['download']

    def get_name(self, obj):
        customer_name = obj.icp_identifier.customer_profile.customer_name
        customer_no = obj.icp_identifier.customer_profile.customer_no
        return customer_name + ' (' + customer_no + ')'
    get_name.admin_order_field  = 'icp_identifier__customer_profile__customer_name'  #Allows column order sorting
    get_name.short_description = 'Customer name'  #Renames column head

    def download(self, request, queryset):
        # add download limit of 10 files only - else raise error message
       
        try:
            if len(queryset)==1:
                for f in queryset:
                    remote_key = f.filepath + '/' + f.filename
                    url = download_single_from_s3(bucket_name=bucket, remote_key=remote_key, expires_in=600)
                    return HttpResponseRedirect(url)

            elif len(queryset)!=1:
                if len(queryset) > 10:
                    messages.add_message(request, messages.WARNING, "Sorry, only a maximum of 10 files at a time is allowed.")
                else:
                    zip_filename, zf, byte_stream = download_multiple_from_s3(queryset, expires_in=600)
                    response = HttpResponse(byte_stream.getvalue(), content_type="application/x-zip-compressed")
                    response['Content-Disposition'] = 'attachment; filename=%s' % zip_filename

                    return response

            return redirect('/admin/customers/halfhourreads/')
        except:
            messages.add_message(request, messages.WARNING, "Sorry, something's gone wrong. Please try again.")
    
    download.short_description = "Download selected file(s)"


@admin.register(MidnightReads)
class MidnightReadsAdmin(ImportExportActionModelAdmin):
    resource_class = MidnightReadsResource
    list_display = ('get_name','icp_identifier', 'meter_serial_number','channel_number','rcc_period','energy_flow_direction','channel_total_at_datetime', 'channel_total_read','filename')
    date_hierarchy = 'channel_total_at_datetime'
    list_filter = (CustomerNameFilter,'icp_identifier_id__mep','icp_identifier_id__active','channel_total_reading_type','energy_flow_direction','rcc_period',)
    search_fields = [
        'icp_identifier_id__icp_identifier',
        'meter_serial_number',
        'rcc_period',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',
        'filepath',
        'filename',
        'icp_identifier_id__price_category_code__price_category_code',
        ]

    actions = ImportExportActionModelAdmin.actions + ['download']

    actions = ImportExportActionModelAdmin.actions + ['download']

    def get_name(self, obj):
        customer_name = obj.icp_identifier.customer_profile.customer_name
        customer_no = obj.icp_identifier.customer_profile.customer_no
        return customer_name + ' (' + customer_no + ')'
    get_name.admin_order_field  = 'icp_identifier__customer_profile__customer_name'  #Allows column order sorting
    get_name.short_description = 'Customer name'  #Renames column head

    def download(self, request, queryset):
        # add download limit of 10 files only - else raise error message
       
        try:
            if len(queryset)==1:
                for f in queryset:
                    remote_key = f.filepath + '/' + f.filename
                    url = download_single_from_s3(bucket_name=bucket, remote_key=remote_key, expires_in=600)
                    return HttpResponseRedirect(url)

            elif len(queryset)!=1:
                if len(queryset) > 10:
                    messages.add_message(request, messages.WARNING, "Sorry, only a maximum of 10 files at a time is allowed.")
                else:
                    zip_filename, zf, byte_stream = download_multiple_from_s3(queryset, expires_in=600)
                    response = HttpResponse(byte_stream.getvalue(), content_type="application/x-zip-compressed")
                    response['Content-Disposition'] = 'attachment; filename=%s' % zip_filename

                    return response

            return redirect('/admin/customers/midnightreads/')
        except:
            messages.add_message(request, messages.WARNING, "Sorry, something's gone wrong. Please try again.")
    
    download.short_description = "Download selected file(s)"

@admin.register(RegisterReads)
class RegisterReadsAdmin(ImportExportActionModelAdmin):
    resource_class = RegisterReadsResource
    list_display = ('get_name','icp_identifier', 'meter_serial_number','register_number','rcc_period','timestamp', 'stoptime', 'energy_flow_direction', 'value', 'filename')
    date_hierarchy = 'timestamp'
    list_filter = (CustomerNameFilter,'icp_identifier_id__mep','icp_identifier_id__active','reading_type','energy_flow_direction','rcc_period',)
    search_fields = [
        'icp_identifier_id__icp_identifier',
        'meter_serial_number',
        'rcc_period',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',
        'filepath',
        'filename',
        'icp_identifier_id__price_category_code__price_category_code',
        ]

    actions = ImportExportActionModelAdmin.actions + ['download']

    def get_name(self, obj):
        customer_name = obj.icp_identifier.customer_profile.customer_name
        customer_no = obj.icp_identifier.customer_profile.customer_no
        return customer_name + ' (' + customer_no + ')'
    get_name.admin_order_field  = 'icp_identifier__customer_profile__customer_name'  #Allows column order sorting
    get_name.short_description = 'Customer name'  #Renames column head

    def download(self, request, queryset):
        # add download limit of 10 files only - else raise error message
       
        try:
            if len(queryset)==1:
                for f in queryset:
                    remote_key = f.filepath + '/' + f.filename
                    url = download_single_from_s3(bucket_name=bucket, remote_key=remote_key, expires_in=600)
                    return HttpResponseRedirect(url)

            elif len(queryset)!=1:
                if len(queryset) > 10:
                    messages.add_message(request, messages.WARNING, "Sorry, only a maximum of 10 files at a time is allowed.")
                else:
                    zip_filename, zf, byte_stream = download_multiple_from_s3(queryset, expires_in=600)
                    response = HttpResponse(byte_stream.getvalue(), content_type="application/x-zip-compressed")
                    response['Content-Disposition'] = 'attachment; filename=%s' % zip_filename

                    return response

            return redirect('/admin/customers/registerreads/')
        except:
            messages.add_message(request, messages.WARNING, "Sorry, something's gone wrong. Please try again.")
    
    download.short_description = "Download selected file(s)"

@admin.register(CustomerInvoices)
class CustomerInvoicesAdmin(ImportExportActionModelAdmin):
    resource_class = CustomerInvoicesResource
    list_display = ('get_name','icp_identifier', 'invoice_date', 'invoice_number','item_code', 'customer_category', 'quantity', 'unit_amount')
    date_hierarchy = 'invoice_date'
    list_filter = (CustomerNameFilter,'icp_identifier_id__mep','icp_identifier_id__active')
    search_fields = [
        'item_code__item_code',
        'customer_category',
        'invoice_number',
        'icp_identifier_id__icp_identifier',
        'icp_identifier_id__poc__rgst_poc',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',
        'icp_identifier_id__price_category_code__price_category_code',
        ]

    def get_name(self, obj):
        customer_name = obj.icp_identifier.customer_profile.customer_name
        customer_no = obj.icp_identifier.customer_profile.customer_no
        return customer_name + ' (' + customer_no + ')'
    get_name.admin_order_field  = 'icp_identifier__customer_profile__customer_name'  #Allows column order sorting
    get_name.short_description = 'Customer name'  #Renames column head

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('create_invoice/', self.admin_site.admin_view(self.create_invoice), name='create_invoice')
        ]
        return my_urls + urls

    def create_invoice(self, request):
        request.current_app = self.admin_site.name

        form = BillingFormCustomers()

        if 'apply' in request.POST:

            form = BillingFormCustomers(request.POST)

            if form.is_valid():

                cd = form.cleaned_data

                # Prepare invoice import file
                cd = form.cleaned_data
                b_month = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').month)
                b_year = int(datetime.datetime.strptime(cd.get('consumption_month'), '%Y-%m-%d').year)

                try:
                    json_response = raise_invoices(month=b_month,year=b_year)

                    if json_response['Status']=='OK':
                        messages.add_message(request, messages.SUCCESS, "Successfully added {} records to billing".format(len(json_response['Invoices'])))
                    else:
                        messages.add_message(request, messages.ERROR, str(json_response['Status']))
                except Exception as e:
                    messages.add_message(request, messages.ERROR, 'ERROR: No data exists, [{}]'.format(e))
                
                return redirect('/admin/customers/')

        context = self.admin_site.each_context(request)
        context.update({
                "form": form,
                "action_name": "create",
                "button_text": "Create Now",
                "title":"Draft Invoices",
        })

        return render(request, 'admin/confirm.html', context)


class RsIcpListAdmin(admin.ModelAdmin):
    list_display = ('get_name','icp_identifier', 'mep', 'icp_status','poc', 'rec_type', 'install_type', 'address_property_name')
    list_filter = (CustomerNameFilter,'icp_identifier_id__mep','icp_identifier_id__active',)
    search_fields = [
        'icp_identifier_id__icp_identifier',
        'icp_identifier_id__customer_profile__customer_no',
        'icp_identifier_id__customer_profile__customer_name',
        'icp_identifier_id__customer_profile__customer_firstname',
        'icp_identifier_id__customer_profile__customer_middlename',
        'icp_identifier_id__customer_profile__customer_lastname',
        ]

    def get_name(self, obj):
        customer_name = obj.icp_identifier.customer_profile.customer_name
        customer_no = obj.icp_identifier.customer_profile.customer_no
        return customer_name + ' (' + customer_no + ')'
    get_name.admin_order_field  = 'icp_identifier__customer_profile__customer_name'  #Allows column order sorting
    get_name.short_description = 'Customer name'  #Renames column head

admin.site.register(RsIcpList, RsIcpListAdmin)

@admin.register(MissingHalfHourReads)
class MissingHalfHourReadsAdmin(ImportExportActionModelAdmin):
    list_display = ('get_name','icp_identifier','meter_serial_number','rcc_period','energy_flow_direction','from_datetime','interval_number','consumption_value','reading_type')
    list_filter = (CustomerNameFilter,'icp_identifier_id__mep','icp_identifier_id__active','rcc_period',)
    date_hierarchy = 'from_datetime'
    actions = ImportExportActionModelAdmin.actions + ['estimate_mr','estimate_rr','estimate_hhr','estimate_default','update']

    def get_name(self, obj):
        customer_name = obj.icp_identifier.customer_profile.customer_name
        customer_no = obj.icp_identifier.customer_profile.customer_no
        return customer_name + ' (' + customer_no + ')'
    get_name.admin_order_field  = 'icp_identifier__customer_profile__customer_name'  #Allows column order sorting
    get_name.short_description = 'Customer name'  #Renames column head

    def estimate_mr(self, request, queryset):
            
        # Initial setup of data
        if 'apply' in request.POST:
            result = {}
            for i in queryset:

                def firstFunc():
                    # If midnight read available for either side of present day, apportion based on daily consumption, evenly spread across missing intervals
                    exante_obj = MidnightReads.objects.get(
                        channel_total_at_datetime__year=(i.from_datetime - pd.DateOffset(days=1)).year,
                        channel_total_at_datetime__month=(i.from_datetime - pd.DateOffset(days=1)).month,
                        channel_total_at_datetime__day=(i.from_datetime - pd.DateOffset(days=1)).day,

                        icp_identifier__icp_identifier=i.icp_identifier,
                        meter_serial_number=i.meter_serial_number,
                        channel_number=i.channel_number,
                        logical_channel=i.logical_channel,
                        rcc_period=i.rcc_period,
                        energy_flow_direction=i.energy_flow_direction,
                        )

                    expost_obj = MidnightReads.objects.get(
                        channel_total_at_datetime__year=(i.from_datetime + pd.DateOffset(days=1)).year,
                        channel_total_at_datetime__month=(i.from_datetime + pd.DateOffset(days=1)).month,
                        channel_total_at_datetime__day=(i.from_datetime + pd.DateOffset(days=1)).day,

                        icp_identifier__icp_identifier=i.icp_identifier,
                        meter_serial_number=i.meter_serial_number,
                        channel_number=i.channel_number,
                        logical_channel=i.logical_channel,
                        rcc_period=i.rcc_period,
                        energy_flow_direction=i.energy_flow_direction,
                        )

                    daily_change = (float(expost_obj.channel_total_read) - float(exante_obj.channel_total_read)) / 2

                    start_time = datetime.datetime(
                        year=i.from_datetime.year,
                        month=i.from_datetime.month,
                        day=i.from_datetime.day,
                        hour=23,
                        minute=59,
                        )
                    
                    end_time = datetime.datetime(
                        year=i.from_datetime.year,
                        month=i.from_datetime.month,
                        day=i.from_datetime.day,
                        hour=0,
                        minute=0,
                        )

                    timezone = pytz.timezone(settings.TIME_ZONE)
                    start_time = timezone.localize(start_time)
                    end_time = timezone.localize(end_time)
                    obj_datetime = timezone.localize(i.from_datetime)

                    total_time = start_time - end_time
                    total_intervals = int(round(total_time.seconds / 60 / 60)) * 2
                    
                    value = round(daily_change / total_intervals, 4)
                    i.consumption_value = value
                    i.uom = exante_obj.uom
                    
                    i.hhr_flag = 'Y'
                    i.reading_type = 'E'
                    i.to_datetime = i.from_datetime + pd.DateOffset(minutes=29, seconds=59)
                    
                    td = obj_datetime - end_time
                    int_datetime = int(((td.seconds / 60) / 30) + 1)
                    i.interval_number = int_datetime
                    
                    i.save()
                    
                    result = 'SUCCESS'

                    return result
               
                try:
                    result[i] = firstFunc()
                except Exception as e:
                    result[i] = e
                    print('Error: ', e)
                    self.message_user(request, result[i], level=messages.ERROR)
                    break
        
            self.message_user(request, 'SUCCESS', level=messages.INFO) if all(x=='SUCCESS' for x in result.values()) else None
            return redirect('/admin/customers/missinghalfhourreads/')

        context = {
            "action_name": "estimate_mr",
            "button_text": "Estimate rows",
            "objects": queryset,
            "title":"Estimate missing data using Midnight Reads",
            }

        return render(request, 'admin/confirm.html', context)

    estimate_mr.short_description = "Estimate data - MR Method"

    def estimate_rr(self, request, queryset):
            
        # Initial setup of data
        if 'apply' in request.POST:
            result = {}
            for i in queryset:

                def secondFunc():
                    # If no midnight read available, use Register Reads
                    exante_obj = RegisterReads.objects.filter(
                        timestamp__year=(i.from_datetime - pd.DateOffset(days=1)).year,
                        timestamp__month=(i.from_datetime - pd.DateOffset(days=1)).month,
                        timestamp__day=(i.from_datetime - pd.DateOffset(days=1)).day,

                        icp_identifier__icp_identifier=i.icp_identifier,
                        meter_serial_number=i.meter_serial_number,
                        register_number=i.channel_number,
                        logical_channel=i.logical_channel,
                        rcc_period=i.rcc_period,
                        energy_flow_direction=i.energy_flow_direction,
                        ).latest('timestamp')

                    expost_obj = RegisterReads.objects.filter(
                        timestamp__year=(i.from_datetime + pd.DateOffset(days=1)).year,
                        timestamp__month=(i.from_datetime + pd.DateOffset(days=1)).month,
                        timestamp__day=(i.from_datetime + pd.DateOffset(days=1)).day,

                        icp_identifier__icp_identifier=i.icp_identifier,
                        meter_serial_number=i.meter_serial_number,
                        register_number=i.channel_number,
                        logical_channel=i.logical_channel,
                        rcc_period=i.rcc_period,
                        energy_flow_direction=i.energy_flow_direction,
                        ).latest('timestamp')

                    daily_change = (float(expost_obj.value) - float(exante_obj.value)) / 2

                    start_time = datetime.datetime(
                        year=i.from_datetime.year,
                        month=i.from_datetime.month,
                        day=i.from_datetime.day,
                        hour=23,
                        minute=59,
                        )
                    
                    end_time = datetime.datetime(
                        year=i.from_datetime.year,
                        month=i.from_datetime.month,
                        day=i.from_datetime.day,
                        hour=0,
                        minute=0,
                        )

                    timezone = pytz.timezone(settings.TIME_ZONE)
                    start_time = timezone.localize(start_time)
                    end_time = timezone.localize(end_time)
                    obj_datetime = timezone.localize(i.from_datetime)

                    total_time = start_time - end_time
                    total_intervals = int(round(total_time.seconds / 60 / 60)) * 2
                    
                    value = round(daily_change / total_intervals, 4)
                    i.consumption_value = value
                    i.uom = exante_obj.uom
                    
                    i.hhr_flag = 'Y'
                    i.reading_type = 'E'
                    i.to_datetime = i.from_datetime + pd.DateOffset(minutes=29, seconds=59)
                    
                    td = obj_datetime - end_time
                    int_datetime = int(((td.seconds / 60) / 30) + 1)
                    i.interval_number = int_datetime
                    
                    i.save()
                    result = 'SUCCESS'
                    return result
               
                try:
                    result[i] = secondFunc()
                except Exception as e:
                    result[i] = e
                    print('Error: ', e)
                    self.message_user(request, result[i], level=messages.ERROR)
                    break
            self.message_user(request, 'SUCCESS', level=messages.INFO) if all(x=='SUCCESS' for x in result.values()) else None
            return redirect('/admin/customers/missinghalfhourreads/')

        context = {
            "action_name": "estimate_rr",
            "button_text": "Estimate rows",
            "objects": queryset,
            "title":"Estimate missing data based on Register Reads",
            }

        return render(request, 'admin/confirm.html', context)

    estimate_rr.short_description = "Estimate data - RR Method"

    def estimate_hhr(self, request, queryset):
            
        # Initial setup of data
        if 'apply' in request.POST:
            result = {}
            for i in queryset:

                def thirdFunc():
                    # If no Midnight or Register Reads available, use most recent weekday with actual data:
                    PrevWeekValue = HalfHourReads.objects.filter(
                                # from_datetime__year=(i.from_datetime).year,
                                # from_datetime__month=(i.from_datetime).month,

                                from_datetime__hour=(i.from_datetime).hour,
                                from_datetime__minute=(i.from_datetime).minute,
                                from_datetime__second=(i.from_datetime).second,

                                from_datetime__week_day=[1,2,3,4,5,6,7,1][i.from_datetime.isoweekday()],

                                icp_identifier__icp_identifier=i.icp_identifier,
                                meter_serial_number=i.meter_serial_number,
                                channel_number=i.channel_number,
                                logical_channel=i.logical_channel,
                                rcc_period=i.rcc_period,
                                energy_flow_direction=i.energy_flow_direction,
                        ).order_by('-from_datetime').first()

                    i.consumption_value = PrevWeekValue.consumption_value
                    i.uom = PrevWeekValue.uom
                    
                    i.hhr_flag = PrevWeekValue.hhr_flag
                    i.reading_type = 'E'
                    i.to_datetime = i.from_datetime + pd.DateOffset(minutes=29, seconds=59)

                    start_time = datetime.datetime(
                        year=i.from_datetime.year,
                        month=i.from_datetime.month,
                        day=i.from_datetime.day,
                        hour=0,
                        minute=0,
                        )

                    timezone = pytz.timezone(settings.TIME_ZONE)
                    start_time = timezone.localize(start_time)
                    from_time = timezone.localize(i.from_datetime)
                    td = from_time - start_time
                    interval = int(((td.total_seconds() / 60) / 30) + 1)
                    i.interval_number = interval
                    i.save()
                    result = 'SUCCESS'
                    return result
               
                try:
                    result[i] = thirdFunc()
                except Exception as e:
                    result[i] = e
                    print('Error: ', e)
                    self.message_user(request, result[i], level=messages.ERROR)
                    break

            self.message_user(request, 'SUCCESS', level=messages.INFO) if all(x=='SUCCESS' for x in result.values()) else None
            return redirect('/admin/customers/missinghalfhourreads/')

        context = {
            "action_name": "estimate_hhr",
            "button_text": "Estimate rows",
            "objects": queryset,
            "title":"Estimate missing data using HHRs",
            }

        return render(request, 'admin/confirm.html', context)

    estimate_hhr.short_description = "Estimate data - HHR Method"

    def estimate_default(self, request, queryset):
            
        # Initial setup of data
        form = InputField()

        if 'apply' in request.POST:

            form = InputField(request.POST)

            if form.is_valid():
                cd = form.cleaned_data
                result = {}
                for i in queryset:

                    def fourthFunc(cd):

                        i.consumption_value = cd.get('consumption_value')
                        i.energy_flow_direction = cd.get('energy_flow_direction')
                        i.meter_serial_number = cd.get('meter_serial_number')
                        i.logical_channel = cd.get('logical_channel')
                        i.channel_number = cd.get('channel_number')
                        i.rcc_period = cd.get('rcc_period')

                        i.uom = 'KWH'
                        
                        i.hhr_flag = 'Y'
                        i.reading_type = 'E'
                        i.to_datetime = i.from_datetime + pd.DateOffset(minutes=29, seconds=59)

                        start_time = datetime.datetime(
                            year=i.from_datetime.year,
                            month=i.from_datetime.month,
                            day=i.from_datetime.day,
                            hour=0,
                            minute=0,
                            )

                        timezone = pytz.timezone(settings.TIME_ZONE)
                        start_time = timezone.localize(start_time)
                        from_time = timezone.localize(i.from_datetime)
                        td = from_time - start_time
                        interval = int(((td.total_seconds() / 60) / 30) + 1)
                        i.interval_number = interval
                        i.save()
                        result = 'SUCCESS'
                        return result

                    try:
                        result[i] = fourthFunc(cd)
                    except Exception as e:
                        result[i] = e
                        print('Error: ', e)
                        self.message_user(request, result[i], level=messages.ERROR)
                        break

                self.message_user(request, 'SUCCESS', level=messages.INFO) if all(x=='SUCCESS' for x in result.values()) else None

                return redirect('/admin/customers/missinghalfhourreads/')

        context = {
            "form":form,
            "action_name": "estimate_default",
            "button_text": "Estimate rows",
            "objects": queryset,
            "title":"Estimate missing data using a default value",
            }

        return render(request, 'admin/confirm.html', context)

    estimate_default.short_description = "Estimate data - Default Value Method"

    def update(self, request, queryset):

        if 'apply' in request.POST:

            for i in queryset:
                new_obj = MissingHalfHourReads.objects.get(id=i.pk)
                row_entry = HalfHourReads(
                    icp_identifier = new_obj.icp_identifier,
                    meter_serial_number = new_obj.meter_serial_number,
                    logical_channel = new_obj.logical_channel,
                    channel_number = new_obj.channel_number,
                    rcc_period = new_obj.rcc_period,
                    energy_flow_direction = new_obj.energy_flow_direction,
                    interval_number = new_obj.interval_number,
                    from_datetime = new_obj.from_datetime,
                    to_datetime = new_obj.to_datetime,
                    consumption_value = new_obj.consumption_value,
                    reading_type = new_obj.reading_type,
                    uom = new_obj.uom,
                    hhr_flag = new_obj.hhr_flag,
                    filename = 'CheckBox',
                    filepath = 'CheckBox',
                )

                row_entry.save()
                new_obj.delete()

            self.message_user(request, 'Missing rows estimates updated to main DB')

            return redirect('/admin/customers/missinghalfhourreads/')

        context = {
            "action_name": "update",
            "button_text": "Update estimated rows",
            "objects": queryset,
            "title":"Update estimated data",
            }

        return render(request, 'admin/confirm.html', context)

    update.short_description = "Update values in DB"

@admin.register(EventNotifications)
class EventNotificationsAdmin(ImportExportActionModelAdmin):
    resource_class = EventNotificationsResource
    list_display = ('date_received','filepath','filename','comment',)
    date_hierarchy = 'date_received'
    list_filter = ('filepath',)
    actions = ImportExportActionModelAdmin.actions + ['download']

    def download(self, request, queryset):
        # add download limit of 10 files only - else raise error message
       
        if len(queryset)==1:
            for f in queryset:
                remote_key = f.filepath + '/' + f.filename
                url = download_single_from_s3(bucket_name=bucket, remote_key=remote_key, expires_in=600)
                return HttpResponseRedirect(url)

        elif len(queryset)!=1:
            zip_filename, zf, byte_stream = download_multiple_from_s3(queryset, expires_in=600)
            response = HttpResponse(byte_stream.getvalue(), content_type="application/x-zip-compressed")
            response['Content-Disposition'] = 'attachment; filename=%s' % zip_filename

            return response

        return redirect('/admin/customers/eventnotifications/')
    
    download.short_description = "Download selected file(s)"