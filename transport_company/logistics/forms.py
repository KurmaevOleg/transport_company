# logistics/forms.py

from django import forms
from .models import TransportationRequest, CargoType
from django.utils import timezone


class TransportationRequestForm(forms.ModelForm):
    class Meta:
        model = TransportationRequest
        fields = [
            'cargo_type', 'cargo_description', 'cargo_weight', 'cargo_volume',
            'pickup_address', 'delivery_address', 'requested_pickup_time',
            'requested_delivery_time'
        ]
        widgets = {
            'requested_pickup_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'requested_delivery_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cargo_type'].queryset = CargoType.objects.all()

    def clean(self):
        cleaned_data = super().clean()
        pickup_time = cleaned_data.get('requested_pickup_time')
        delivery_time = cleaned_data.get('requested_delivery_time')

        if pickup_time and delivery_time:
            if delivery_time <= pickup_time:
                raise forms.ValidationError('Время доставки должно быть позже времени погрузки')

            if pickup_time < timezone.now():
                raise forms.ValidationError('Время погрузки не может быть в прошлом')

        return cleaned_data


class DispatcherAssignmentForm(forms.Form):
    driver = forms.ModelChoiceField(
        queryset=None,
        label='Водитель',
        required=True
    )
    vehicle = forms.ModelChoiceField(
        queryset=None,
        label='Транспортное средство',
        required=True
    )

    def __init__(self, *args, **kwargs):
        request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        if request:
            from .services import TransportationService

            # Находим подходящих водителей
            suitable_drivers = TransportationService.find_suitable_drivers(
                request.cargo_type,
                request.requested_pickup_time,
                request.requested_delivery_time
            )

            # Находим подходящий транспорт
            suitable_vehicles = TransportationService.find_suitable_vehicles(
                request.cargo_type,
                request.cargo_weight,
                request.cargo_volume
            )

            self.fields['driver'].queryset = suitable_drivers
            self.fields['vehicle'].queryset = suitable_vehicles