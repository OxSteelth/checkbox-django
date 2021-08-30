from rest_framework import serializers
from customers.models import HalfHourReads

class HalfHourReadsSerializer(serializers.ModelSerializer):
    from_date = serializers.DateField()
    total = serializers.DecimalField(max_digits=12, decimal_places=4)

    class Meta:
        model = HalfHourReads
        fields = [
            'from_date',
            'meter_serial_number',
            'energy_flow_direction',
            'total']