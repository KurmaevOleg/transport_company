# logistics/models.py

from django.db import models
from django.core.validators import MinValueValidator
from accounts.models import CustomUser
from decimal import Decimal


class VehicleCategory(models.Model):
    """Категории транспортных средств"""
    name = models.CharField(max_length=50, verbose_name='Название категории')
    description = models.TextField(verbose_name='Описание', blank=True, null=True)

    class Meta:
        verbose_name = 'Категория транспортного средства'
        verbose_name_plural = 'Категории транспортных средств'

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    """Грузовые автомобили"""
    VEHICLE_TYPES = (
        ('truck', 'Грузовик'),
        ('van', 'Фургон'),
        ('trailer', 'Прицеп'),
        ('special', 'Специальный транспорт'),
    )

    license_plate = models.CharField(max_length=20, verbose_name='Гос. номер', unique=True)
    make = models.CharField(max_length=100, verbose_name='Марка')
    model = models.CharField(max_length=100, verbose_name='Модель')
    year = models.IntegerField(verbose_name='Год выпуска')
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPES, verbose_name='Тип транспортного средства')
    capacity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Вместимость (м³)',
        validators=[MinValueValidator(0)]
    )
    payload_capacity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Грузоподъемность (т)',
        validators=[MinValueValidator(0)]
    )
    category = models.ForeignKey(
        VehicleCategory,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Категория'
    )
    is_available = models.BooleanField(default=True, verbose_name='Доступен')
    last_maintenance = models.DateField(verbose_name='Последнее ТО', blank=True, null=True)

    class Meta:
        verbose_name = 'Автомобиль'
        verbose_name_plural = 'Автомобили'

    def __str__(self):
        return f"{self.make} {self.model} ({self.license_plate})"


class DriverLicenseCategory(models.Model):
    """Категории водительских прав"""
    CATEGORY_CHOICES = (
        ('C', 'C - Грузовые автомобили'),
        ('D', 'D - Автобусы'),
        ('E', 'E - Прицепы'),
        ('CE', 'CE - Грузовики с прицепами'),
        ('DE', 'DE - Автобусы с прицепами'),
    )

    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, verbose_name='Категория прав')

    class Meta:
        verbose_name = 'Категория водительских прав'
        verbose_name_plural = 'Категории водительских прав'

    def __str__(self):
        return self.get_category_display()


class Driver(models.Model):
    """Водители"""
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        verbose_name='Пользователь'
    )
    license_number = models.CharField(max_length=50, verbose_name='Номер водительского удостоверения')
    license_categories = models.ManyToManyField(
        DriverLicenseCategory,
        verbose_name='Категории прав'
    )
    experience_years = models.IntegerField(
        verbose_name='Стаж вождения (лет)',
        validators=[MinValueValidator(0)]
    )
    is_available = models.BooleanField(default=True, verbose_name='Доступен')
    phone = models.CharField(max_length=20, verbose_name='Контактный телефон')

    class Meta:
        verbose_name = 'Водитель'
        verbose_name_plural = 'Водители'

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.license_number})"


class CargoType(models.Model):
    """Типы грузов"""
    name = models.CharField(max_length=100, verbose_name='Название типа груза')
    description = models.TextField(verbose_name='Описание', blank=True, null=True)
    requires_special_vehicle = models.BooleanField(default=False, verbose_name='Требуется специальный транспорт')
    requires_special_license = models.BooleanField(default=False, verbose_name='Требуются специальные права')
    base_price_per_km = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Базовая цена за км',
        validators=[MinValueValidator(0)]
    )

    class Meta:
        verbose_name = 'Тип груза'
        verbose_name_plural = 'Типы грузов'

    def __str__(self):
        return self.name


class TransportationRequest(models.Model):
    """Заявки на перевозку"""
    STATUS_CHOICES = (
        ('pending', 'Ожидает рассмотрения'),
        ('approved', 'Одобрена'),
        ('rejected', 'Отклонена'),
        ('assigned', 'Назначена'),
        ('in_progress', 'В процессе'),
        ('completed', 'Завершена'),
    )

    client = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        verbose_name='Клиент',
        related_name='transportation_requests'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    # Информация о грузе
    cargo_type = models.ForeignKey(
        CargoType,
        on_delete=models.PROTECT,
        verbose_name='Тип груза'
    )
    cargo_description = models.TextField(verbose_name='Описание груза')
    cargo_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Вес груза (т)',
        validators=[MinValueValidator(0)]
    )
    cargo_volume = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Объем груза (м³)',
        validators=[MinValueValidator(0)]
    )

    # Маршрут
    pickup_address = models.CharField(max_length=255, verbose_name='Адрес погрузки')
    delivery_address = models.CharField(max_length=255, verbose_name='Адрес доставки')
    distance_km = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Расстояние (км)',
        validators=[MinValueValidator(0)]
    )

    # Сроки
    requested_pickup_time = models.DateTimeField(verbose_name='Желаемое время погрузки')
    requested_delivery_time = models.DateTimeField(verbose_name='Желаемое время доставки')

    # Стоимость
    calculated_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='Рассчитанная стоимость',
        blank=True,
        null=True
    )
    final_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='Финальная стоимость',
        blank=True,
        null=True
    )

    # Статус
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Статус'
    )
    rejection_reason = models.TextField(verbose_name='Причина отклонения', blank=True, null=True)

    class Meta:
        verbose_name = 'Заявка на перевозку'
        verbose_name_plural = 'Заявки на перевозку'
        ordering = ['-created_at']

    def __str__(self):
        return f"Заявка #{self.id} от {self.client.username}"

    def calculate_price(self):
        """Рассчитать стоимость перевозки"""
        if self.cargo_type and self.distance_km is not None:
            # Приводим distance_km к Decimal
            distance = Decimal(str(self.distance_km))  # str() — чтобы избежать потери точности

            base_price = self.cargo_type.base_price_per_km * distance

            # Добавляем коэффициент за вес и объем
            weight_factor = Decimal('1') + (Decimal(str(self.cargo_weight)) / Decimal('10'))
            volume_factor = Decimal('1') + (Decimal(str(self.cargo_volume)) / Decimal('20'))

            self.calculated_price = base_price * weight_factor * volume_factor
            return self.calculated_price
        return None


class Assignment(models.Model):
    """Назначение заявки на водителя и транспорт"""
    request = models.OneToOneField(
        TransportationRequest,
        on_delete=models.CASCADE,
        verbose_name='Заявка',
        related_name='assignment'
    )
    driver = models.ForeignKey(
        Driver,
        on_delete=models.PROTECT,
        verbose_name='Водитель'
    )
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.PROTECT,
        verbose_name='Транспортное средство'
    )
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name='Время назначения')
    estimated_pickup_time = models.DateTimeField(verbose_name='Расчетное время погрузки')
    estimated_delivery_time = models.DateTimeField(verbose_name='Расчетное время доставки')
    completion_status = models.CharField(
        max_length=20,
        choices=[
            ('assigned', 'Назначена'),
            ('started', 'Начата'),
            ('pickup_complete', 'Погрузка завершена'),
            ('in_transit', 'В пути'),
            ('delivery_complete', 'Доставка завершена'),
        ],
        default='assigned',
        verbose_name='Статус выполнения'
    )

    class Meta:
        verbose_name = 'Назначение перевозки'
        verbose_name_plural = 'Назначения перевозок'

    def __str__(self):
        return f"Назначение для заявки #{self.request.id}"