from rest_framework import serializers
from .models import Dataset


class DatasetSerializer(serializers.ModelSerializer):
    row_count = serializers.SerializerMethodField()
    profile = serializers.SerializerMethodField()
    versions = serializers.SerializerMethodField()

    class Meta:
        model = Dataset
        fields = [
            "id", "original_name", "title", "description", "file_type", "file_hash",
            "uploaded_at", "status", "header_row", "last_row", "pii_columns",
            "period_start", "period_end", "row_count", "profile", "versions",
        ]

    def get_row_count(self, obj):
        v = obj.version("original")
        return v.row_count if v else None

    def get_profile(self, obj):
        v = obj.version("original")
        return v.profile if v else None

    def get_versions(self, obj):
        return {v.kind: v.row_count for v in obj.versions.all()}


class DatasetSummarySerializer(serializers.ModelSerializer):
    row_count = serializers.SerializerMethodField()

    class Meta:
        model = Dataset
        fields = ["id", "original_name", "title", "row_count", "uploaded_at"]

    def get_row_count(self, obj):
        v = obj.version("original")
        return v.row_count if v else None