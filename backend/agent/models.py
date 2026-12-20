from django.db import models

from pipeline.models import Dataset


class Chat(models.Model):
    class State(models.TextChoices):
        IDLE = "idle", "Idle"
        RUNNING = "running", "Working"
        WAITING = "waiting", "Waiting for you"

    class AllowMode(models.TextChoices):
        ASK = "ask", "Ask every time"
        CHAT = "chat", "Allow for this chat"

    title = models.CharField(max_length=200, default="New chat")
    datasets = models.ManyToManyField(Dataset, blank=True, related_name="chats")
    state = models.CharField(max_length=20, choices=State.choices, default=State.IDLE)
    allow_mode = models.CharField(max_length=10, choices=AllowMode.choices, default=AllowMode.ASK)
    transcript = models.JSONField(default=list, blank=True)   # the conversation in the AI's own format
    processed_until = models.PositiveIntegerField(default=0)   # last user message id added to the transcript
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "You"
        ASSISTANT = "assistant", "TaiVision"

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=20, choices=Role.choices)
    content = models.TextField(blank=True)
    data = models.JSONField(default=dict, blank=True)   # kind, suggestion pills, KPI tiles, charts
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class Step(models.Model):
    """One thing the agent does or wants to do, shown live in the chat."""

    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for permission"
        APPROVED = "approved", "Approved"
        RUNNING = "running", "Running"
        DONE = "done", "Done"
        DENIED = "denied", "Denied"
        FAILED = "failed", "Failed"

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="steps")
    kind = models.CharField(max_length=40)          # inspect, clean_plan, analyse, merge, chart, kpi...
    title = models.CharField(max_length=300)        # plain language: "Check which amounts are not numbers"
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RUNNING)
    detail = models.JSONField(default=dict, blank=True)  # why, code, data version used, result
    decision = models.CharField(max_length=20, blank=True)   # allow, deny, allow_chat, allow_all
    user_reply = models.TextField(blank=True)
    tool_call_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]


class AgentSettings(models.Model):
    """One row only: app-wide agent settings."""
    allow_all = models.BooleanField(default=False)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj



class Memory(models.Model):
    """A finding worth keeping, e.g. 'October 2026: NHIF was 42% of revenue (clean data)'."""
    text = models.TextField()
    dataset_ids = models.JSONField(default=list, blank=True)
    chat = models.ForeignKey(Chat, null=True, blank=True, on_delete=models.SET_NULL, related_name="memories")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]