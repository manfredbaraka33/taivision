from django.db import models


class Report(models.Model):
    title = models.CharField(max_length=200, default="Untitled report")
    chat = models.ForeignKey("agent.Chat", null=True, blank=True, on_delete=models.SET_NULL, related_name="reports")
    number_check = models.JSONField(default=dict, blank=True)   # numbers in the text that no tool result contains
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title


class ReportItem(models.Model):
    class Kind(models.TextChoices):
        CHART = "chart", "Chart"
        TABLE = "table", "Table"
        KPIS = "kpis", "Key figures"
        TEXT = "text", "Text"

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="items")
    position = models.PositiveIntegerField(default=0)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    title = models.CharField(max_length=300, blank=True)
    data = models.JSONField(default=dict, blank=True)   # a frozen copy of the chart, table or KPIs
    text = models.TextField(blank=True)                  # text sections: the text; other items: a note under them
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]