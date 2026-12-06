import hmac
import logging

from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import APIException, AuthenticationFailed, PermissionDenied

logger = logging.getLogger("bookings")

HEADER = "HTTP_X_SERVICE_SECRET"


class ServicePrincipal:
    is_authenticated = True
    is_anonymous = False


class ServiceSecretAuthentication(BaseAuthentication):
    """Shared-secret auth for service-to-service calls (header: X-Service-Secret).

    Missing header -> 401, wrong secret -> 403. The secret is never logged.
    """

    def authenticate(self, request):
        expected = settings.SERVICE_TO_SERVICE_SECRET
        if not expected:
            logger.error("SERVICE_TO_SERVICE_SECRET is not configured; internal API disabled")
            raise APIException("Internal API is not configured.")
        provided = request.META.get(HEADER)
        if not provided:
            raise AuthenticationFailed("Missing service credentials.")
        if not hmac.compare_digest(provided.encode(), expected.encode()):
            logger.warning("Rejected internal API call with invalid service secret")
            raise PermissionDenied("Invalid service credentials.")
        return (ServicePrincipal(), None)

    def authenticate_header(self, request):
        return "X-Service-Secret"
