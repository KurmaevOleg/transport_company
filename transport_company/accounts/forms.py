# accounts/forms.py

from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser


class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'user_type',
                  'phone', 'company_name', 'is_legal_entity')


class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'user_type',
                  'phone', 'company_name', 'is_legal_entity')


class ClientRegistrationForm(UserCreationForm):
    phone = forms.CharField(max_length=20, required=True)
    is_legal_entity = forms.BooleanField(required=False, label='Я юридическое лицо')
    company_name = forms.CharField(max_length=255, required=False, label='Название компании')

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2', 'first_name', 'last_name')

    def clean(self):
        cleaned_data = super().clean()
        is_legal_entity = cleaned_data.get('is_legal_entity')
        company_name = cleaned_data.get('company_name')

        if is_legal_entity and not company_name:
            raise forms.ValidationError('Пожалуйста, укажите название компании')

        return cleaned_data


class DispatcherRegistrationForm(UserCreationForm):
    phone = forms.CharField(max_length=20, required=True)

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2', 'first_name', 'last_name')