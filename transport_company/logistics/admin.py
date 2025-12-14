# logistics/admin.py
from django.contrib import admin
from .models import (
    VehicleCategory, Vehicle, DriverLicenseCategory, Driver,
    CargoType, TransportationRequest, Assignment
)

@admin.register(VehicleCategory)
class VehicleCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ['license_plate', 'make', 'model', 'year', 'vehicle_type', 'capacity', 'payload_capacity', 'category', 'is_available']
    list_filter = ['vehicle_type', 'is_available', 'category']
    search_fields = ['license_plate', 'make', 'model']

@admin.register(DriverLicenseCategory)
class DriverLicenseCategoryAdmin(admin.ModelAdmin):
    list_display = ['category']
    search_fields = ['category']

@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ['user', 'license_number', 'experience_years', 'is_available', 'phone']
    list_filter = ['is_available', 'experience_years']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'license_number']

@admin.register(CargoType)
class CargoTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'requires_special_vehicle', 'requires_special_license', 'base_price_per_km']
    list_filter = ['requires_special_vehicle', 'requires_special_license']
    search_fields = ['name']

@admin.register(TransportationRequest)
class TransportationRequestAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'cargo_type', 'status', 'created_at', 'calculated_price']
    list_filter = ['status', 'cargo_type', 'created_at']
    search_fields = ['client__username', 'client__first_name', 'client__last_name']
    date_hierarchy = 'created_at'

@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ['request', 'driver', 'vehicle', 'assigned_at', 'completion_status']
    list_filter = ['completion_status']
    search_fields = ['request__id', 'driver__user__username']