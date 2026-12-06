from django.utils import timezone
from rest_framework import serializers

from .models import Booking, Ticket


class BookingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["passenger_name", "departure", "destination", "travel_date"]

    def validate_passenger_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Passenger name must be at least 2 characters.")
        return value

    def validate_travel_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("Travel date cannot be in the past.")
        return value

    def validate(self, attrs):
        attrs["departure"] = attrs["departure"].strip()
        attrs["destination"] = attrs["destination"].strip()
        if not attrs["departure"] or not attrs["destination"]:
            raise serializers.ValidationError("Departure and destination are required.")
        if attrs["departure"].lower() == attrs["destination"].lower():
            raise serializers.ValidationError("Departure and destination must be different.")
        return attrs


class TicketSerializer(serializers.ModelSerializer):
    booking_id = serializers.UUIDField(source="booking.id", read_only=True)
    qr_code_url = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = ["id", "ticket_id", "booking_id", "status", "qr_code_url", "created_at", "used_at"]

    def get_qr_code_url(self, obj) -> str | None:
        if not obj.qr_code:
            return None
        request = self.context.get("request")
        url = obj.qr_code.url
        return request.build_absolute_uri(url) if request else url


class BookingDetailSerializer(serializers.ModelSerializer):
    tickets = TicketSerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "passenger_name", "departure", "destination", "travel_date", "created_at", "tickets"]


class ConsumeRequestSerializer(serializers.Serializer):
    ticket_id = serializers.CharField(max_length=64)


class ConsumeResponseSerializer(serializers.Serializer):
    ticket_id = serializers.CharField()
    result = serializers.ChoiceField(choices=["CONSUMED", "NOT_FOUND", "CANCELLED", "ALREADY_USED"])
    message = serializers.CharField()
