from django.urls import path

from . import views

urlpatterns = [
    path("validate/", views.ValidateTicketView.as_view(), name="validate"),
    path("validations/", views.ValidationListView.as_view(), name="validation-list"),
    path("validations/stats/", views.ValidationStatsView.as_view(), name="validation-stats"),
    path("validations/<uuid:pk>/", views.ValidationDetailView.as_view(), name="validation-detail"),
]
