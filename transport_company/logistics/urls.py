# logistics/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.TransportationRequestListView.as_view(), name='request_list'),
    path('request/<int:pk>/', views.TransportationRequestDetailView.as_view(), name='request_detail'),
    path('request/new/', views.TransportationRequestCreateView.as_view(), name='request_create'),
    path('request/<int:pk>/edit/', views.TransportationRequestUpdateView.as_view(), name='request_update'),

    # Диспетчер
    path('dispatcher/', views.dispatcher_dashboard, name='dispatcher_dashboard'),
    path('dispatcher/request/<int:pk>/process/', views.process_request, name='process_request'),
    path('dispatcher/request/<int:pk>/assign/', views.assign_request_manual, name='assign_request_manual'),
    path('dispatcher/assignment/<int:pk>/complete/', views.complete_assignment, name='complete_assignment'),
]