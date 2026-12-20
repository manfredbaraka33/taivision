from pathlib import Path

from django.conf import settings

from .masking import mask_dataframe
from .models import DatasetVersion
from .profiling import build_profile


def _paths(dataset_id, kind):
    folder = settings.DATA_DIR / "parquet"
    folder.mkdir(parents=True, exist_ok=True)
    return (folder / f"dataset_{dataset_id}_{kind}.parquet",
            folder / f"dataset_{dataset_id}_{kind}_masked.parquet")


def save_version(dataset, kind, df, pii_columns, notes=None):
    """Save real + masked copies of one version, with its profile."""
    real_path, masked_path = _paths(dataset.pk, kind)
    masked = mask_dataframe(df, pii_columns)
    df.to_parquet(real_path, index=False)
    masked.to_parquet(masked_path, index=False)
    version, _ = DatasetVersion.objects.update_or_create(
        dataset=dataset, kind=kind,
        defaults={
            "parquet_path": str(real_path),
            "masked_parquet_path": str(masked_path),
            "row_count": len(df),
            "profile": build_profile(df, masked, pii_columns),
            "notes": notes or [],
        },
    )
    return version


def delete_dataset_files(dataset):
    for v in dataset.versions.all():
        for p in (v.parquet_path, v.masked_parquet_path):
            if p:
                Path(p).unlink(missing_ok=True)
    if dataset.file:
        dataset.file.delete(save=False)