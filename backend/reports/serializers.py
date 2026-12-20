from rest_framework import serializers
from .models import Report, ReportItem


class ReportItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportItem
        fields = ["id", "position", "kind", "title", "data", "text"]


class ReportSerializer(serializers.ModelSerializer):
    items = ReportItemSerializer(many=True, read_only=True)

    class Meta:
        model = Report
        fields = ["id", "title", "created_at", "updated_at", "items", "number_check"]


class ReportListSerializer(serializers.ModelSerializer):
    item_count = serializers.IntegerField(source="items.count", read_only=True)

    class Meta:
        model = Report
        fields = ["id", "title", "updated_at", "item_count"]