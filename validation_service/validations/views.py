import logging

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .booking_client import BookingServiceUnavailable, consume_ticket
from .models import Validation
from .serializers import (
    StatsSerializer,
    ValidateRequestSerializer,
    ValidateResponseSerializer,
    ValidationSerializer,
)

logger = logging.getLogger("validations")

# Booking Service "result" code -> message (used when the body has no usable message)
MESSAGES = {
    "NOT_FOUND": "Ticket does not exist",
    "CANCELLED": "Ticket has been cancelled",
    "ALREADY_USED": "Ticket has already been used",
}


class ValidateTicketView(APIView):
    @extend_schema(
        request=ValidateRequestSerializer,
        responses={200: ValidateResponseSerializer, 404: ValidateResponseSerializer,
                   409: ValidateResponseSerializer, 400: None, 503: None},
        summary="Validate a scanned ticket ID",
        description="200 = ACCEPTED. 404 = unknown ticket (REJECTED). 409 = used/cancelled (REJECTED). "
                    "503 = Booking Service unavailable (nothing recorded, ticket NOT rejected).",
    )
    def post(self, request):
        serializer = ValidateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket_id = serializer.validated_data["ticket_id"]

        try:
            code, body = consume_ticket(ticket_id)
        except BookingServiceUnavailable as exc:
            logger.error("Validation could not be completed ticket_id=%s reason=%s", ticket_id, exc)
            return Response({"ticket_id": ticket_id, "detail": "Booking Service unavailable, please retry."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        if code == 200:
            result_status, message, http_code = Validation.Status.ACCEPTED, "Ticket successfully validated", 200
        elif code in (404, 409):
            message = MESSAGES.get(body.get("result"), body.get("message") or "Ticket rejected")
            result_status, http_code = Validation.Status.REJECTED, code
        else:  # unexpected 4xx (e.g. 400): treat as a service problem, don't reject the ticket
            logger.error("Unexpected Booking Service status=%s ticket_id=%s", code, ticket_id)
            return Response({"ticket_id": ticket_id, "detail": "Unexpected response from Booking Service."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        Validation.objects.create(ticket_id=ticket_id, status=result_status, message=message)
        if result_status == Validation.Status.ACCEPTED:
            logger.info("Validation accepted ticket_id=%s", ticket_id)
        else:
            logger.info("Validation rejected ticket_id=%s reason=%s", ticket_id, message)
        return Response({"ticket_id": ticket_id, "status": result_status, "message": message}, status=http_code)


class ValidationListView(generics.ListAPIView):
    queryset = Validation.objects.all()
    serializer_class = ValidationSerializer


class ValidationDetailView(generics.RetrieveAPIView):
    queryset = Validation.objects.all()
    serializer_class = ValidationSerializer
    lookup_field = "pk"


class ValidationStatsView(APIView):
    @extend_schema(responses=StatsSerializer, summary="Validation statistics")
    def get(self, request):
        qs = Validation.objects.all()
        return Response({
            "total_attempts": qs.count(),
            "accepted": qs.filter(status=Validation.Status.ACCEPTED).count(),
            "rejected": qs.filter(status=Validation.Status.REJECTED).count(),
        })
