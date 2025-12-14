# accounts/models.py

from django.db import models
from django.contrib.auth.models import AbstractUser


class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('client', 'Клиент'),
        ('dispatcher', 'Диспетчер'),
    )

    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPE_CHOICES,
        default='client',
        verbose_name='Тип пользователя'
    )

    phone = models.CharField(
        max_length=20,
        verbose_name='Телефон',
        blank=True,
        null=True
    )

    company_name = models.CharField(
        max_length=255,
        verbose_name='Название компании',
        blank=True,
        null=True,
        help_text='Для юридических лиц'
    )

    is_legal_entity = models.BooleanField(
        default=False,
        verbose_name='Юридическое лицо'
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_user_type_display()})"