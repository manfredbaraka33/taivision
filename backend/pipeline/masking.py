import hashlib
import hmac
import re

from django.conf import settings

_WHOLE_NUMBER_FLOAT = re.compile(r"^(\d+)\.0+$")


def normalise_id(value):
    """Make the same ID look the same, however the file stored it.
    '100655', ' 100655 ', '100655.0' -> '100655'
    'amina  shija', 'AMINA SHIJA'   -> 'AMINA SHIJA'
    Leading zeros are kept: '0100655' may be a different ID in some systems."""
    v = " ".join(str(value).split())          # trim and collapse inner spaces
    m = _WHOLE_NUMBER_FLOAT.match(v)
    if m:
        v = m.group(1)                         # drop a trailing .0
    return v.upper()


def mask_value(value):
    """Same ID always gives the same code, in every file."""
    v = normalise_id(value)
    if v == "":
        return ""
    digest = hmac.new(settings.MASK_SALT.encode(), v.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"ID-{digest[:10]}"


def mask_dataframe(df, pii_columns):
    masked = df.copy()
    for col in pii_columns:
        codes = {v: mask_value(v) for v in masked[col].unique()}
        masked[col] = masked[col].map(codes)
    return masked