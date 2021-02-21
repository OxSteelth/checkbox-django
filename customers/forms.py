from django import forms
from .models import *
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
import datetime, calendar
from utils.inputs import choices

YEAR_CHOICES = [(r, r) for r in range(2020, datetime.date.today().year+1)]
MONTH_CHOICES = [(r, calendar.month_name[r]) for r in range(1, 13)]

class EventNotificationsForm(forms.ModelForm):

    class Meta:
        model = EventNotifications
        fields = (
            'date_received',
            'filepath',
            'filename',
            'comment')
        labels = {
            'date_received': 'Date received',
            'filepath': 'File path',
            'filename' : 'Filename',
            'comment' : 'Comment',
        }


class CustomersForm(forms.ModelForm):

    def save(self, commit=True):
        instance = super().save(commit=False)

        poc = self.cleaned_data.get('poc')
        price_category_code = self.cleaned_data.get('price_category_code')

        qs = NetworkPricingCategory.objects.all()
        qs = qs.values(*['price_category_code','network'])
        df = pd.DataFrame(list(qs), dtype=str)
        df = df.values.tolist()
        PRICE_CATEGORY_CODE_MAPPER = dict(df)

        qs = NetworkSupplyPoints.objects.filter(distributor__in=[i[1] for i in NETWORK_CODES]).values(*['rgst_poc','distributor']).distinct()
        POC_MAPPER = dict(pd.DataFrame(list(qs), dtype=str).values.tolist())

        if POC_MAPPER[str(poc)]!=PRICE_CATEGORY_CODE_MAPPER[str(price_category_code)]:
            raise ValidationError('Inconsistent POC and Network Price Category Code')
        else:
            if commit:
                instance.network = POC_MAPPER[str(poc)]
                instance.save()

        return instance

    class Meta:
        model = Customers
        exclude = ['customer_no', 'network']
        widgets = {
        'start_date': forms.DateInput(format=('%Y-%m-%d'), attrs={'class':'form-control', 'placeholder':'Select a date', 'type':'date'}),
        'finalled_date': forms.DateInput(format=('%Y-%m-%d'), attrs={'class':'form-control', 'placeholder':'Select a date', 'type':'date'}),
        'last_validated_at': forms.DateInput(format=('%Y-%m-%d'), attrs={'class':'form-control', 'placeholder':'Select a date', 'type':'date'}),
        }


class YearMonthForm(forms.Form):

    month = forms.ChoiceField(choices=MONTH_CHOICES)
    year = forms.ChoiceField(choices=YEAR_CHOICES)
