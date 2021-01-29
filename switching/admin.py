from django.contrib import admin
from .models import *

class SwitchNotificationsAdmin(admin.ModelAdmin):
    list_display = [f.name for f in SwitchNotifications._meta.get_fields()]

class NTSwitchAdmin(admin.ModelAdmin):
    list_display = ('id', 'icp_identifier', 'property_name', 'transfer_date', 'switch_type', 'proposed_profiles', 'user_reference')

class ANSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in ANSwitch._meta.get_fields()]

class NWSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in NWSwitch._meta.get_fields()]

class AWSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in AWSwitch._meta.get_fields()]

class ACSwitchAdmin(admin.ModelAdmin):
    list_display = [f.name for f in ACSwitch._meta.get_fields()]


class CSSwitchComponentAdmin(admin.TabularInline):
    model = CSSwitchComponent
    extra = 1

class CSSwitchInstallationAdmin(admin.ModelAdmin):
    list_display = (
        'icp_identifier',
        'meter_installation_id',
        )
    inlines = [CSSwitchComponentAdmin,]

class RRSwitchComponentAdmin(admin.TabularInline):
    model = RRSwitchComponent
    extra = 1

class RRSwitchInstallationAdmin(admin.ModelAdmin):
    list_display = (
        'icp_identifier',
        'meter_installation_id',
        )
    inlines = [RRSwitchComponentAdmin,]


admin.site.register(SwitchNotifications, SwitchNotificationsAdmin)
admin.site.register(RegistryNotifications)

admin.site.register(NTSwitch, NTSwitchAdmin)
admin.site.register(ANSwitch, ANSwitchAdmin)
admin.site.register(NWSwitch, NWSwitchAdmin)
admin.site.register(AWSwitch, AWSwitchAdmin)
admin.site.register(ACSwitch, ACSwitchAdmin)

admin.site.register(CSSwitchInstallation,CSSwitchInstallationAdmin)
admin.site.register(RRSwitchInstallation,RRSwitchInstallationAdmin)