from rest_framework import serializers

from pipeline.serializers import DatasetSummarySerializer
from .models import AgentSettings, Chat, Message, Step


class ChatListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chat
        fields = ["id", "title", "state", "updated_at"]


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "data", "created_at"]


class StepSerializer(serializers.ModelSerializer):
    class Meta:
        model = Step
        fields = ["id", "kind", "title", "status", "detail", "decision", "user_reply", "created_at", "updated_at"]


class ChatDetailSerializer(serializers.ModelSerializer):
    datasets = DatasetSummarySerializer(many=True, read_only=True)
    messages = MessageSerializer(many=True, read_only=True)
    steps = StepSerializer(many=True, read_only=True)
    allow_all = serializers.SerializerMethodField()

    class Meta:
        model = Chat
        fields = ["id", "title", "state", "allow_mode", "allow_all", "created_at", "updated_at",
                  "datasets", "messages", "steps"]

    def get_allow_all(self, obj):
        return AgentSettings.get().allow_all