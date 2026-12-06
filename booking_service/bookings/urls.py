from django.urls import path

from . import views

urlpatterns = [
    path("bookings/", views.BookingListCreateView.as_view(), name="booking-list-create"),
    path("bookings/<uuid:pk>/", views.BookingDetailView.as_view(), name="booking-detail"),
    path("tickets/<str:ticket_id>/", views.TicketDetailView.as_view(), name="ticket-detail"),
    path("tickets/<str:ticket_id>/qr/", views.TicketQRView.as_view(), name="ticket-qr"),
    path("tickets/<str:ticket_id>/cancel/", views.TicketCancelView.as_view(), name="ticket-cancel"),
    path("internal/tickets/consume/", views.InternalTicketConsumeView.as_view(), name="ticket-consume"),
]
