# logistics/services.py

from django.utils import timezone
from django.db.models import Q
from .models import TransportationRequest, Driver, Vehicle, Assignment, CargoType
import datetime
from decimal import Decimal



class TransportationService:
    @staticmethod
    def calculate_distance(pickup_address, delivery_address):
        """
        Здесь должна быть реализация расчета расстояния между адресами.
        Для примера возвращаем фиксированное значение как Decimal.
        """
        # В реальном проекте — API Яндекс.Карт или Google Maps
        return Decimal('100.00')

    @staticmethod
    def find_suitable_drivers(cargo_type, pickup_time, delivery_time):
        """
        Найти подходящих водителей для перевозки
        """
        # Определяем необходимые категории прав
        required_categories = []
        if cargo_type.requires_special_license:
            # Здесь можно добавить логику для определения конкретных категорий
            required_categories = ['C', 'CE']  # Пример для грузов

        # Находим доступных водителей
        available_drivers = Driver.objects.filter(
            is_available=True,
            user__is_active=True
        )

        # Фильтруем по категориям прав
        if required_categories:
            available_drivers = available_drivers.filter(
                license_categories__category__in=required_categories
            ).distinct()

        # Проверяем доступность водителей в указанный период
        # В реальном проекте здесь должна быть проверка на занятость водителя
        return available_drivers

    @staticmethod
    def find_suitable_vehicles(cargo_type, cargo_weight, cargo_volume):
        """
        Найти подходящие транспортные средства
        """
        # Базовый запрос для доступных автомобилей
        available_vehicles = Vehicle.objects.filter(is_available=True)

        # Фильтрация по грузоподъемности и вместимости
        suitable_vehicles = available_vehicles.filter(
            Q(payload_capacity__gte=cargo_weight) &
            Q(capacity__gte=cargo_volume)
        )

        # Если требуется специальный транспорт
        if cargo_type.requires_special_vehicle:
            suitable_vehicles = suitable_vehicles.filter(
                vehicle_type='special'
            )

        return suitable_vehicles.order_by('payload_capacity', 'capacity')

    @staticmethod
    def can_fulfill_request(request):
        """
        Проверить, можно ли выполнить заявку в указанные сроки
        """
        current_time = timezone.now()

        # Проверяем, что заявка еще не просрочена
        if request.requested_pickup_time < current_time:
            return False, "Время погрузки уже прошло"

        # Рассчитываем минимальное время выполнения
        distance = request.distance_km  # Decimal
        avg_speed = Decimal('60')  # км/ч - средняя скорость
        driving_time_hours = distance / avg_speed  # Decimal

        # Добавляем время на погрузку/разгрузку
        loading_time_hours = Decimal('1')  # час
        unloading_time_hours = Decimal('1')  # час

        total_time_hours = driving_time_hours + loading_time_hours + unloading_time_hours

        # Преобразуем в секунды для точного timedelta
        total_seconds = int(total_time_hours * Decimal('3600'))

        # Рассчитываем минимальное время доставки
        min_delivery_time = request.requested_pickup_time + datetime.timedelta(seconds=total_seconds)

        if min_delivery_time > request.requested_delivery_time:
            return False, f"Невозможно доставить в указанные сроки. Минимальное время доставки: {min_delivery_time.strftime('%d.%m.%Y %H:%M')}"

        # Проверяем наличие подходящих водителей и транспорта
        suitable_drivers = TransportationService.find_suitable_drivers(
            request.cargo_type,
            request.requested_pickup_time,
            request.requested_delivery_time
        )

        suitable_vehicles = TransportationService.find_suitable_vehicles(
            request.cargo_type,
            request.cargo_weight,
            request.cargo_volume
        )

        if not suitable_drivers.exists():
            return False, "Нет доступных водителей с подходящими категориями прав"

        if not suitable_vehicles.exists():
            return False, "Нет подходящего транспорта для данного груза"

        return True, "Заявка может быть выполнена"

    @staticmethod
    def assign_request(request, dispatcher):
        """
        Назначить заявку на водителя и транспорт
        """
        # Находим подходящих водителей и транспорт
        suitable_drivers = TransportationService.find_suitable_drivers(
            request.cargo_type,
            request.requested_pickup_time,
            request.requested_delivery_time
        )

        suitable_vehicles = TransportationService.find_suitable_vehicles(
            request.cargo_type,
            request.cargo_weight,
            request.cargo_volume
        )

        if not suitable_drivers.exists() or not suitable_vehicles.exists():
            request.status = 'rejected'
            request.rejection_reason = "Нет доступных водителей или транспортных средств"
            request.save()
            return False

        # Выбираем первого подходящего водителя и транспорт
        driver = suitable_drivers.first()
        vehicle = suitable_vehicles.first()

        # Создаем назначение
        assignment = Assignment.objects.create(
            request=request,
            driver=driver,
            vehicle=vehicle,
            estimated_pickup_time=request.requested_pickup_time,
            estimated_delivery_time=request.requested_delivery_time
        )

        # Обновляем статус заявки
        request.status = 'assigned'
        request.final_price = request.calculated_price
        request.save()

        # Обновляем статусы водителя и транспорта
        driver.is_available = False
        driver.save()

        vehicle.is_available = False
        vehicle.save()

        return True

    @staticmethod
    def reject_request(request, reason):
        """
        Отклонить заявку
        """
        request.status = 'rejected'
        request.rejection_reason = reason
        request.save()