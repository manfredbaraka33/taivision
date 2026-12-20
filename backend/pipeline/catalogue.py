from datetime import date
from pathlib import Path


def column_kind(col):
    if col["pii"]:
        return "personal (masked)"
    if col["filled"] == 0:
        return "empty"
    if (col.get("numeric") or {}).get("share_after_cleanup", 0) >= 0.95:
        return "number"
    if (col.get("date") or {}).get("share", 0) >= 0.95:
        return "date"
    return "text"


def detect_period(profile):
    """The fullest date column decides the period the dataset covers."""
    best = None
    for col in profile["columns"]:
        d = col.get("date") or {}
        if d.get("share", 0) >= 0.9 and d.get("min") and not col["pii"]:
            if best is None or col["filled"] > best["filled"]:
                best = col
    if not best:
        return None, None
    return date.fromisoformat(best["date"]["min"]), date.fromisoformat(best["date"]["max"])


def default_title(dataset):
    return Path(dataset.original_name).stem.replace("_", " ").strip()


def refresh_catalogue(dataset):
    original = dataset.version("original")
    if original and original.profile:
        dataset.period_start, dataset.period_end = detect_period(original.profile)
    if not dataset.title:
        dataset.title = default_title(dataset)


def catalogue_entry(dataset):
    versions = {v.kind: v for v in dataset.versions.all()}
    original = versions.get("original")
    profile = original.profile if original else None
    return {
        "id": dataset.pk,
        "title": dataset.title or default_title(dataset),
        "description": dataset.description,
        "file": dataset.original_name,
        "uploaded_at": dataset.uploaded_at.isoformat(),
        "period": {
            "start": dataset.period_start.isoformat() if dataset.period_start else None,
            "end": dataset.period_end.isoformat() if dataset.period_end else None,
        },
        "rows": original.row_count if original else 0,
        "columns": [{"name": c["name"], "kind": column_kind(c)} for c in profile["columns"]] if profile else [],
        "versions": {kind: v.row_count for kind, v in versions.items()},
    }