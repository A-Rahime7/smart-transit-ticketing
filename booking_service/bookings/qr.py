import io
import logging

import qrcode
from django.core.files.base import ContentFile

logger = logging.getLogger("bookings")


def generate_qr_for_ticket(ticket):
    """Create a PNG QR code containing ONLY the ticket ID and save it to media storage."""
    img = qrcode.make(ticket.ticket_id)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    ticket.qr_code.save(f"{ticket.ticket_id}.png", ContentFile(buffer.getvalue()), save=True)
    logger.info("QR code generated ticket_id=%s file=%s", ticket.ticket_id, ticket.qr_code.name)
