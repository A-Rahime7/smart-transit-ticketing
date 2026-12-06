import uuid

from django.db import models


class Validation(models.Model):
    class Status(models.TextChoices):
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket_id = models.CharField(max_length=64, db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices)
    message = models.TextField()
    validated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-validated_at"]

    def __str__(self):
        return f"{self.ticket_id}: {self.status}"
