from rest_framework import serializers

from .models import Validation


class ValidateRequestSerializer(serializers.Serializer):
    ticket_id = serializers.CharField(max_length=64)

    def validate_ticket_id(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("ticket_id must not be blank.")
        return value


class ValidateResponseSerializer(serializers.Serializer):
    ticket_id = serializers.CharField()
    status = serializers.ChoiceField(choices=["ACCEPTED", "REJECTED"])
    message = serializers.CharField()


class ValidationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Validation
        fields = ["id", "ticket_id", "status", "message", "validated_at"]


class StatsSerializer(serializers.Serializer):
    total_attempts = serializers.IntegerField()
    accepted = serializers.IntegerField()
    rejected = serializers.IntegerField()
