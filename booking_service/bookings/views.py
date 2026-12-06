import logging

from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import ServiceSecretAuthentication
from .models import Booking, Ticket
from .qr import generate_qr_for_ticket
from .serializers import (
    BookingCreateSerializer,
    BookingDetailSerializer,
    ConsumeRequestSerializer,
    ConsumeResponseSerializer,
    TicketSerializer,
)

logger = logging.getLogger("bookings")


class BookingListCreateView(generics.ListCreateAPIView):
    queryset = Booking.objects.prefetch_related("tickets").all()

    def get_serializer_class(self):
        return BookingCreateSerializer if self.request.method == "POST" else BookingDetailSerializer

    @extend_schema(request=BookingCreateSerializer, responses={201: BookingDetailSerializer},
                   summary="Create a booking and auto-generate its ticket + QR code")
    def post(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():  # booking, ticket and QR succeed or fail together
            booking = serializer.save()
            logger.info("Booking created booking_id=%s", booking.id)
            ticket = Ticket.objects.create(booking=booking)
            logger.info("Ticket generated ticket_id=%s booking_id=%s", ticket.ticket_id, booking.id)
            generate_qr_for_ticket(ticket)
        booking = Booking.objects.prefetch_related("tickets").get(pk=booking.pk)
        data = BookingDetailSerializer(booking, context={"request": request}).data
        return Response(data, status=status.HTTP_201_CREATED)

    @extend_schema(responses=BookingDetailSerializer(many=True), summary="List all bookings")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class BookingDetailView(generics.RetrieveAPIView):
    queryset = Booking.objects.prefetch_related("tickets").all()
    serializer_class = BookingDetailSerializer
    lookup_field = "pk"


class TicketDetailView(generics.RetrieveAPIView):
    queryset = Ticket.objects.select_related("booking").all()
    serializer_class = TicketSerializer
    lookup_field = "ticket_id"


class TicketQRView(APIView):
    @extend_schema(responses={(200, "image/png"): OpenApiResponse(description="PNG QR code (contains the ticket ID only)")},
                   summary="Retrieve the ticket QR code image")
    def get(self, request, ticket_id):
        ticket = get_object_or_404(Ticket, ticket_id=ticket_id)
        if not ticket.qr_code:
            raise Http404("QR code not available.")
        return FileResponse(ticket.qr_code.open("rb"), content_type="image/png")


class TicketCancelView(APIView):
    @extend_schema(request=None, responses={200: TicketSerializer, 404: None, 409: None},
                   summary="Cancel an unused ticket")
    def post(self, request, ticket_id):
        with transaction.atomic():
            try:
                ticket = Ticket.objects.select_for_update().get(ticket_id=ticket_id)
            except Ticket.DoesNotExist:
                return Response({"detail": "Ticket does not exist."}, status=status.HTTP_404_NOT_FOUND)
            if ticket.status == Ticket.Status.USED:
                return Response({"detail": "Ticket has already been used and cannot be cancelled."},
                                status=status.HTTP_409_CONFLICT)
            if ticket.status == Ticket.Status.CANCELLED:
                return Response({"detail": "Ticket is already cancelled."}, status=status.HTTP_409_CONFLICT)
            ticket.status = Ticket.Status.CANCELLED
            ticket.save(update_fields=["status"])
        logger.info("Ticket cancelled ticket_id=%s", ticket.ticket_id)
        return Response(TicketSerializer(ticket, context={"request": request}).data)


class InternalTicketConsumeView(APIView):
    """Internal API used by the Validation Service. Booking Service owns ticket status."""

    authentication_classes = [ServiceSecretAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=ConsumeRequestSerializer,
        parameters=[OpenApiParameter("X-Service-Secret", str, OpenApiParameter.HEADER, required=True,
                                     description="Shared service-to-service secret")],
        responses={200: ConsumeResponseSerializer, 401: None, 403: None,
                   404: ConsumeResponseSerializer, 409: ConsumeResponseSerializer},
        summary="(Internal) Validate and consume a ticket",
    )
    def post(self, request):
        serializer = ConsumeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket_id = serializer.validated_data["ticket_id"]

        def reply(code, result, message):
            return Response({"ticket_id": ticket_id, "result": result, "message": message}, status=code)

        with transaction.atomic():
            # select_for_update() is honoured on PostgreSQL/MySQL; SQLite ignores it.
            try:
                ticket = Ticket.objects.select_for_update().get(ticket_id=ticket_id)
            except Ticket.DoesNotExist:
                logger.info("Consume rejected (not found) ticket_id=%s", ticket_id)
                return reply(404, "NOT_FOUND", "Ticket does not exist")
            if ticket.status == Ticket.Status.CANCELLED:
                logger.info("Consume rejected (cancelled) ticket_id=%s", ticket_id)
                return reply(409, "CANCELLED", "Ticket has been cancelled")
            if ticket.status == Ticket.Status.USED:
                logger.info("Consume rejected (already used) ticket_id=%s", ticket_id)
                return reply(409, "ALREADY_USED", "Ticket has already been used")
            # Atomic compare-and-set: only one concurrent caller can flip VALID -> USED.
            updated = Ticket.objects.filter(pk=ticket.pk, status=Ticket.Status.VALID).update(
                status=Ticket.Status.USED, used_at=timezone.now())
            if updated == 0:
                logger.info("Consume lost race ticket_id=%s", ticket_id)
                return reply(409, "ALREADY_USED", "Ticket has already been used")
        logger.info("Ticket consumed ticket_id=%s", ticket_id)
        return reply(200, "CONSUMED", "Ticket successfully consumed")
