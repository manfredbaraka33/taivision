from django.contrib import admin
from .models import Dataset, DatasetVersion


class VersionInline(admin.TabularInline):
    model = DatasetVersion
    extra = 0
    fields = ("kind", "row_count", "created_at")
    readonly_fields = fields


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("title", "original_name", "status", "period_start", "period_end", "uploaded_at")
    inlines = [VersionInline]