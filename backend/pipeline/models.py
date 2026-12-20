from django.db import models


class Dataset(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        CONFIRMED = "confirmed", "Confirmed"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"

    original_name = models.CharField(max_length=255)
    file = models.FileField(upload_to="raw/")
    file_type = models.CharField(max_length=10)
    file_hash = models.CharField(max_length=64, db_index=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPLOADED)

    # Chosen in the preview
    header_row = models.PositiveIntegerField(null=True, blank=True)
    last_row = models.PositiveIntegerField(null=True, blank=True)
    pii_columns = models.JSONField(default=list, blank=True)

    # Catalogue: what the AI reads about this dataset
    title = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def version(self, kind):
        return self.versions.filter(kind=kind).first()

    def __str__(self):
        return f"{self.title or self.original_name} ({self.status})"


class DatasetVersion(models.Model):
    class Kind(models.TextChoices):
        ORIGINAL = "original", "Original"
        CLEAN = "clean", "Clean"
        SET_ASIDE = "set_aside", "Set aside"

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    parquet_path = models.CharField(max_length=500)
    masked_parquet_path = models.CharField(max_length=500)
    row_count = models.PositiveIntegerField(default=0)
    profile = models.JSONField(null=True, blank=True)
    notes = models.JSONField(default=list, blank=True)   # cleaning log, or reasons rows were set aside
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["dataset", "kind"]
        constraints = [models.UniqueConstraint(fields=["dataset", "kind"], name="one_version_per_kind")]

    def __str__(self):
        return f"{self.dataset} · {self.kind}"