# accounts/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import CustomUserCreationForm, ClientRegistrationForm, DispatcherRegistrationForm
from .models import CustomUser


def client_register(request):
    if request.method == 'POST':
        form = ClientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.user_type = 'client'
            user.save()
            messages.success(request, 'Регистрация успешно завершена! Вы можете войти в систему.')
            return redirect('login')
    else:
        form = ClientRegistrationForm()
    return render(request, 'registration/client_register.html', {'form': form})


def dispatcher_register(request):
    if request.method == 'POST':
        form = DispatcherRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.user_type = 'dispatcher'
            user.is_active = False  # Требуется подтверждение администратора
            user.save()
            messages.success(request,
                             'Регистрация успешно завершена! Ваш аккаунт будет активирован после проверки администратором.')
            return redirect('login')
    else:
        form = DispatcherRegistrationForm()
    return render(request, 'registration/dispatcher_register.html', {'form': form})


@login_required
def profile_view(request):
    # Получаем статистику для клиента
    if request.user.user_type == 'client':
        from logistics.models import TransportationRequest
        total_requests = TransportationRequest.objects.filter(client=request.user).count()
        completed_requests = TransportationRequest.objects.filter(client=request.user, status='completed').count()
        rejected_requests = TransportationRequest.objects.filter(client=request.user, status='rejected').count()

        context = {
            'total_requests': total_requests,
            'completed_requests': completed_requests,
            'rejected_requests': rejected_requests,
        }
        return render(request, 'accounts/profile.html', context)

    # Для диспетчера
    return render(request, 'accounts/profile.html')


from django.contrib.auth import logout
from django.shortcuts import redirect
from django.contrib import messages

def custom_logout(request):
    """Кастомный logout, который работает по GET"""
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, 'Вы успешно вышли из системы')
    return redirect('login')  # перенаправляем на страницу входа