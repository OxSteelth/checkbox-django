from django.contrib import admin
import reconciliation.models

# Register your models here.
class HHRVolsAdmin(admin.ModelAdmin):
    list_display = [f.name for f in reconciliation.models.HHRVols._meta.get_fields()]

admin.site.register(reconciliation.models.HHRVols, HHRVolsAdmin)


class ICPDaysAdmin(admin.ModelAdmin):
    list_display = [f.name for f in reconciliation.models.ICPDays._meta.get_fields()]

admin.site.register(reconciliation.models.ICPDays, ICPDaysAdmin)

class BilledAdmin(admin.ModelAdmin):
    list_display = [f.name for f in reconciliation.models.Billed._meta.get_fields()]

admin.site.register(reconciliation.models.Billed, BilledAdmin)

class HHRAggrAdmin(admin.ModelAdmin):
    list_display = [f.name for f in reconciliation.models.HHRAggr._meta.get_fields()]

admin.site.register(reconciliation.models.HHRAggr, HHRAggrAdmin)

admin.site.register(reconciliation.models.ReconciliationNotifications)

admin.site.register(reconciliation.models.ICPMiss)
admin.site.register(reconciliation.models.ICPMSum)
admin.site.register(reconciliation.models.ICPComp)
admin.site.register(reconciliation.models.ICPCSum)
admin.site.register(reconciliation.models.ESupSub)
admin.site.register(reconciliation.models.Accy)
