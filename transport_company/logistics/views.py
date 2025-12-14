from django.shortcuts import render

# logistics/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from .models import TransportationRequest, Assignment, CargoType, Driver, Vehicle
from .forms import TransportationRequestForm, DispatcherAssignmentForm
from .services import TransportationService
from django.utils import timezone



class ClientRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.user_type == 'client'


class DispatcherRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.user_type == 'dispatcher'


class TransportationRequestListView(LoginRequiredMixin, ListView):
    model = TransportationRequest
    template_name = 'logistics/request_list.html'
    context_object_name = 'requests'

    def get_queryset(self):
        if self.request.user.user_type == 'client':
            return TransportationRequest.objects.filter(client=self.request.user)
        elif self.request.user.user_type == 'dispatcher':
            return TransportationRequest.objects.all()
        return TransportationRequest.objects.none()


class TransportationRequestDetailView(LoginRequiredMixin, DetailView):
    model = TransportationRequest
    template_name = 'logistics/request_detail.html'
    context_object_name = 'request'

    def get_queryset(self):
        if self.request.user.user_type == 'client':
            return TransportationRequest.objects.filter(client=self.request.user)
        return TransportationRequest.objects.all()


class TransportationRequestCreateView(ClientRequiredMixin, CreateView):
    model = TransportationRequest
    form_class = TransportationRequestForm
    template_name = 'logistics/request_form.html'
    success_url = reverse_lazy('request_list')

    def form_valid(self, form):
        form.instance.client = self.request.user
        form.instance.distance_km = TransportationService.calculate_distance(
            form.cleaned_data['pickup_address'],
            form.cleaned_data['delivery_address']
        )

        # Рассчитываем стоимость
        form.instance.calculate_price()

        return super().form_valid(form)


class TransportationRequestUpdateView(ClientRequiredMixin, UpdateView):
    model = TransportationRequest
    form_class = TransportationRequestForm
    template_name = 'logistics/request_form.html'
    success_url = reverse_lazy('request_list')

    def get_queryset(self):
        return TransportationRequest.objects.filter(client=self.request.user, status='pending')

    def form_valid(self, form):
        form.instance.distance_km = TransportationService.calculate_distance(
            form.cleaned_data['pickup_address'],
            form.cleaned_data['delivery_address']
        )
        form.instance.calculate_price()
        return super().form_valid(form)


@login_required
def dispatcher_dashboard(request):
    """Дашборд диспетчера"""
    pending_requests = TransportationRequest.objects.filter(status='pending')
    assigned_requests = TransportationRequest.objects.filter(status='assigned')
    in_progress_requests = TransportationRequest.objects.filter(status='in_progress')

    context = {
        'pending_requests': pending_requests,
        'assigned_requests': assigned_requests,
        'in_progress_requests': in_progress_requests,
        'total_pending': pending_requests.count(),
        'total_assigned': assigned_requests.count(),
    }

    return render(request, 'logistics/dispatcher_dashboard.html', context)


@login_required
def process_request(request, pk):
    """Обработка заявки диспетчером"""
    transport_request = get_object_or_404(TransportationRequest, pk=pk, status='pending')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'approve':
            can_fulfill, message = TransportationService.can_fulfill_request(transport_request)

            if can_fulfill:
                # Автоматическое назначение
                if TransportationService.assign_request(transport_request, request.user):
                    messages.success(request, 'Заявка успешно назначена')
                else:
                    messages.error(request, 'Не удалось назначить заявку')
            else:
                # Отклоняем заявку
                TransportationService.reject_request(transport_request, message)
                messages.warning(request, f'Заявка отклонена: {message}')

        elif action == 'reject':
            reason = request.POST.get('rejection_reason', 'Заявка отклонена диспетчером')
            TransportationService.reject_request(transport_request, reason)
            messages.info(request, 'Заявка отклонена')

        return redirect('dispatcher_dashboard')

    return render(request, 'logistics/process_request.html', {
        'request': transport_request
    })


@login_required
def assign_request_manual(request, pk):
    """Ручное назначение заявки"""
    transport_request = get_object_or_404(TransportationRequest, pk=pk, status='pending')

    if request.method == 'POST':
        form = DispatcherAssignmentForm(request.POST, request=transport_request)

        if form.is_valid():
            driver = form.cleaned_data['driver']
            vehicle = form.cleaned_data['vehicle']

            # Создаем назначение
            Assignment.objects.create(
                request=transport_request,
                driver=driver,
                vehicle=vehicle,
                estimated_pickup_time=transport_request.requested_pickup_time,
                estimated_delivery_time=transport_request.requested_delivery_time
            )

            # Обновляем статус
            transport_request.status = 'assigned'
            transport_request.final_price = transport_request.calculated_price
            transport_request.save()

            # Обновляем доступность
            driver.is_available = False
            driver.save()

            vehicle.is_available = False
            vehicle.save()

            messages.success(request, 'Заявка успешно назначена')
            return redirect('dispatcher_dashboard')
    else:
        form = DispatcherAssignmentForm(request=transport_request)

    return render(request, 'logistics/assign_request_manual.html', {
        'request': transport_request,
        'form': form
    })


@login_required
def complete_assignment(request, pk):
    """Завершение перевозки"""
    assignment = get_object_or_404(Assignment, pk=pk)
    transport_request = assignment.request

    if request.method == 'POST':
        completion_status = request.POST.get('completion_status')

        if completion_status == 'completed':
            assignment.completion_status = 'delivery_complete'
            assignment.save()

            transport_request.status = 'completed'
            transport_request.save()

            # Освобождаем водителя и транспорт
            assignment.driver.is_available = True
            assignment.driver.save()

            assignment.vehicle.is_available = True
            assignment.vehicle.save()

            messages.success(request, 'Перевозка успешно завершена')
        else:
            assignment.completion_status = completion_status
            assignment.save()
            messages.info(request, 'Статус перевозки обновлен')

        return redirect('dispatcher_dashboard')

    return render(request, 'logistics/complete_assignment.html', {
        'assignment': assignment
    })


# logistics/views.py (дополнение для дашборда)
@login_required
def dispatcher_dashboard(request):
    """Дашборд диспетчера"""
    # Получаем данные для дашборда
    pending_requests = TransportationRequest.objects.filter(status='pending')
    assigned_requests = TransportationRequest.objects.filter(status='assigned')
    in_progress_requests = TransportationRequest.objects.filter(status='in_progress')

    # Статистика по водителям и транспорту
    available_drivers = Driver.objects.filter(is_available=True).count()
    available_vehicles = Vehicle.objects.filter(is_available=True).count()
    available_drivers_list = Driver.objects.filter(is_available=True)[:5]  # Показываем первых 5
    available_vehicles_list = Vehicle.objects.filter(is_available=True)[:5]

    context = {
        'pending_requests': pending_requests,
        'assigned_requests': assigned_requests,
        'in_progress_requests': in_progress_requests,
        'total_pending': pending_requests.count(),
        'total_assigned': assigned_requests.count(),
        'available_drivers': available_drivers,
        'available_vehicles': available_vehicles,
        'available_drivers_list': available_drivers_list,
        'available_vehicles_list': available_vehicles_list,
        'today': timezone.now(),
    }

    return render(request, 'logistics/dispatcher_dashboard.html', context)
