from django.contrib.auth.models import User
from rest_framework import serializers
from customers.models import HalfHourReads
from utils.models import RetailPriceComponent, RetailPricePlan

class HalfHourReadsSerializer(serializers.ModelSerializer):
    from_date = serializers.DateField()
    total = serializers.DecimalField(max_digits=12, decimal_places=4)

    class Meta:
        model = HalfHourReads
        fields = [
            'from_date',
            'rcc_period',
            'meter_serial_number',
            'energy_flow_direction',
            'total']

class RetailPriceComponentSerializer(serializers.ModelSerializer):  
    item_code = serializers.CharField(max_length=32)
    uom = serializers.CharField(max_length=5)
    rate = serializers.DecimalField(max_digits=12, decimal_places=6)

    class Meta:
        model = RetailPriceComponent
        fields = [
            'item_code',
            'uom',
            'rate']

class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'id','username','first_name','last_name','email','is_superuser','is_staff','is_active','date_joined',
        ]

class PropertyLookupSerializer(serializers.Serializer):
    """Your data serializer, define your fields here."""
    ICPNo = serializers.CharField()
    PropertyName = serializers.CharField()