"""CC-API-008 — DRF serializer exposes all fields."""
from rest_framework import serializers

from models import Account


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = "__all__"
