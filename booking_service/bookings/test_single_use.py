import threading

from django.db import connections
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from rest_framework.test import APIClient

from .models import Booking, Ticket

URL = "/api/internal/tickets/consume/"
SECRET = "test-secret"


@override_settings(SERVICE_TO_SERVICE_SECRET=SECRET)
class SingleUseTicketTests(TransactionTestCase):
    def setUp(self):
        booking = Booking.objects.create(
            passenger_name="Test", departure="A", destination="B", travel_date="2026-12-20"
        )
        self.ticket = Ticket.objects.create(booking=booking)

    def consume(self, ticket_id=None):
        client = APIClient()
        return client.post(
            URL,
            {"ticket_id": ticket_id or self.ticket.ticket_id},
            format="json",
            HTTP_X_SERVICE_SECRET=SECRET,
        )

    def test_second_consume_is_rejected(self):
        self.assertEqual(self.consume().status_code, 200)
        second = self.consume()
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.json()["result"], "ALREADY_USED")

    def test_unknown_ticket_is_404(self):
        self.assertEqual(self.consume("TICKET-DOESNOTEXIST").status_code, 404)

    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_consume_only_one_succeeds(self):
        results = []

        def worker():
            try:
                results.append(self.consume().status_code)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=worker) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(sorted(results), [200, 409, 409, 409, 409])
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.USED)