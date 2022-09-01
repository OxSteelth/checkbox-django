from django.contrib import admin
from .models import *
from import_export.admin import ImportExportActionModelAdmin
from django.contrib import messages
from django.shortcuts import reverse, redirect
from django.core.mail import EmailMessage, BadHeaderError
from django.template.loader import get_template
from django.http import HttpResponse
from reversion.admin import VersionAdmin
from .resource import NewCustomerSignUpResource

# Register your models here.
@admin.register(NewCustomerSignUp)
class NewCustomerSignUpAdmin(VersionAdmin, ImportExportActionModelAdmin):
    resource_class = NewCustomerSignUpResource
    readonly_fields = ('id',)
    fields = [x.name for x in NewCustomerSignUp._meta.get_fields()]
    list_display = ('id','firstname', 'lastname', 'email',
    'icp_identifier', 'address', 'switch_type', 'proposed_transfer_date')
    date_hierarchy = 'proposed_transfer_date'
    list_filter = ('switch_type',)
    actions = ImportExportActionModelAdmin.actions + ['send_email']
    autocomplete_fields = ['proposed_plan','industry']

    def send_email(self, request, queryset):

        for f in queryset:

            # Page render info
            customer_obj = NewCustomerSignUp.objects.get(id=f.id)
            network = RetailPricePlan.objects.values_list('network', flat=True).get(customer_category=customer_obj.proposed_plan)
            network = dict(NETWORK_CODES)[network]
            customer_quote = list(RetailPriceComponent.objects.values_list(*['uom','rate']).filter(customer_category__customer_category=customer_obj.proposed_plan))
            
            if customer_quote:
                fixd_con, vari_kwh = [item for item in customer_quote if 'CON' in item][0][1], [item for item in customer_quote if 'KWH' in item][0][1]
            else:
                fixd_con, vari_kwh = None, None

            # Email confirmation
            try:
                # send email to customer once payment is confirmed
                replyto = 'info@tensor.co.nz'

                ctx = {
                    'firstname': customer_obj.firstname,
                    'property_name': customer_obj.address,
                    'icp': customer_obj.icp_identifier,
                    'network': network,
                    'fixed_price': fixd_con,
                    'var_price': vari_kwh,
                    'urlhome': reverse('index'),
                    'urlterms': reverse('terms'),
                    'urlprivacy': reverse('privacy'),
                    'urloutages': reverse('outages'),
                    'replyto': replyto,
                }
                message = get_template('personal/mail_template_signup.html').render(ctx)
                msg = EmailMessage(
                    'Welcome to Tensor NZ',
                    message,
                    [],
                    [customer_obj.email],
                    ['info@tensor.co.nz','9199665@bcc.hubspot.com'],
                    reply_to=[replyto],
                    headers={'Message-ID': 'CheckBox'},
                    )
                msg.content_subtype = "html"  # Main content is now text/html
                msg.send()

            except BadHeaderError:
                return HttpResponse('Invalid header found.')

        messages.add_message(request, messages.SUCCESS, "{} email(s) have been sent".format(len(queryset)))

        return redirect('/admin/personal/newcustomersignup/')

    send_email.short_description = "Send welcome email to customer(s)"