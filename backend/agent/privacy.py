import re
from contextvars import ContextVar

import pandas as pd

from pipeline.masking import mask_value
from pipeline.models import Dataset

current_step = ContextVar("current_step", default=None)
MIN_LEN = 3   # values shorter than this are not swapped (too many false matches)


def pii_map(refs):
    """{real value: code} for the personal columns of every dataset in refs, read from the real data."""
    mapping = {}
    for dataset_id in {r.get("dataset_id") for r in refs}:
        ds = Dataset.objects.filter(pk=dataset_id).first()
        if not ds or not ds.pii_columns:
            continue
        for version in ds.versions.all():
            try:
                df = pd.read_parquet(version.parquet_path, columns=list(ds.pii_columns))
            except Exception:
                continue
            for col in df.columns:
                for v in df[col].dropna().astype(str).str.strip().unique():
                    if len(v) >= MIN_LEN:
                        mapping.setdefault(v, mask_value(v))
    return mapping


def mask_text(text, mapping):
    if not text or not mapping:
        return text
    low = text.lower()
    hits = [v for v in mapping if v.lower() in low]
    if not hits:
        return text
    hits.sort(key=len, reverse=True)
    pattern = re.compile("|".join(r"(?<!\w)" + re.escape(v) + r"(?:\.0+)?(?!\w)" for v in hits), re.IGNORECASE)
    lookup = {v.lower(): mapping[v] for v in hits}
    return pattern.sub(lambda m: lookup.get(re.sub(r"\.0+$", "", m.group(0)).lower(), "[masked]"), text)


def mask_for_ai(text, refs):
    """Replace real personal values in text with their codes. Used on everything the AI receives."""
    return mask_text(text, pii_map(refs)) if refs else text