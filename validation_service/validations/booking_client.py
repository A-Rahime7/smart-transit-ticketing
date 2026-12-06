"""HTTP client for the Booking Service internal API (never touches its database)."""
import logging

import requests
from django.conf import settings

logger = logging.getLogger("validations")


class BookingServiceUnavailable(Exception):
    """Booking Service unreachable, timed out, misconfigured or returned an unexpected response."""


def consume_ticket(ticket_id):
    """Ask the Booking Service to consume a ticket. Returns (http_status, json_body)."""
    if not settings.SERVICE_TO_SERVICE_SECRET:
        logger.error("SERVICE_TO_SERVICE_SECRET is not configured")
        raise BookingServiceUnavailable("Service authentication is not configured")

    url = f"{settings.BOOKING_SERVICE_URL}/api/internal/tickets/consume/"
    try:
        response = requests.post(
            url,
            json={"ticket_id": ticket_id},
            headers={"X-Service-Secret": settings.SERVICE_TO_SERVICE_SECRET},
            timeout=settings.BOOKING_SERVICE_TIMEOUT,
        )
    except requests.Timeout:
        logger.error("Booking Service timeout url=%s", url)
        raise BookingServiceUnavailable("Booking Service timed out")
    except requests.ConnectionError:
        logger.error("Booking Service connection failed url=%s", url)
        raise BookingServiceUnavailable("Booking Service is unreachable")
    except requests.RequestException as exc:
        logger.error("Booking Service request error: %s", type(exc).__name__)
        raise BookingServiceUnavailable("Booking Service request failed")

    if response.status_code in (401, 403):
        logger.error("Booking Service rejected service credentials status=%s", response.status_code)
        raise BookingServiceUnavailable("Booking Service rejected service credentials")
    if response.status_code >= 500:
        logger.error("Booking Service error status=%s", response.status_code)
        raise BookingServiceUnavailable("Booking Service returned an error")
    try:
        body = response.json()
    except ValueError:
        logger.error("Booking Service returned non-JSON body status=%s", response.status_code)
        raise BookingServiceUnavailable("Booking Service returned an invalid response")
    return response.status_code, body
