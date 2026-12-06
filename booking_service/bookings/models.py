import uuid

from django.db import models


def generate_ticket_id():
    """Human-readable unique ticket identifier, e.g. TICKET-9F3A1C0B7D2E."""
    while True:
        candidate = f"TICKET-{uuid.uuid4().hex[:12].upper()}"
        if not Ticket.objects.filter(ticket_id=candidate).exists():
            return candidate


class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    passenger_name = models.CharField(max_length=150)
    departure = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    travel_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.passenger_name}: {self.departure} -> {self.destination}"


class Ticket(models.Model):
    class Status(models.TextChoices):
        VALID = "VALID", "Valid"
        USED = "USED", "Used"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="tickets")
    ticket_id = models.CharField(max_length=64, unique=True, default=generate_ticket_id, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.VALID)
    qr_code = models.ImageField(upload_to="qr_codes/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ticket_id} ({self.status})"
