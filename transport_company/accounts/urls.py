# accounts/urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', views.custom_logout, name='logout'),
    path('register/client/', views.client_register, name='client_register'),
    path('register/dispatcher/', views.dispatcher_register, name='dispatcher_register'),
    path('profile/', views.profile_view, name='profile'),
]