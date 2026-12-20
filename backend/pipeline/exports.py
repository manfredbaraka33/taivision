import re
from io import BytesIO

import pandas as pd
from openpyxl.utils import get_column_letter

EXPORT_TYPES = {
    "csv": "text/csv",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
EXCEL_MAX_ROWS = 1_048_575
RENAME = {"_row": "original_row", "_reason": "reason", "_detail": "detail"}
NUMBER_TEXT = r"^-?\d+(\.\d+)?$"
DATE_TEXT = r"^\d{4}-\d{2}-\d{2}$"


def _typed(df, skip):
    """Turn text columns that are really numbers or dates into numbers or dates.
    Skips ticked personal columns, IDs with leading zeros, and very long digit strings."""
    out = df.copy()
    for c in out.columns:
        if c in skip:
            continue
        s = out[c].astype(str).str.strip()
        filled = s[s != ""]
        if filled.empty:
            continue
        blanks_as_nan = s.where(s != "")
        if (filled.str.match(NUMBER_TEXT).all()
                and not filled.str.match(r"^-?0\d").any()
                and filled.str.replace(r"[-.]", "", regex=True).str.len().max() <= 15):
            out[c] = pd.to_numeric(blanks_as_nan, errors="coerce")
        elif filled.str.match(DATE_TEXT).all():
            out[c] = pd.to_datetime(blanks_as_nan, errors="coerce", format="%Y-%m-%d")
    return out


def _safe_text(df):
    """Text that starts with = + @ would run as a formula in Excel. A leading apostrophe stops that."""
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_numeric_dtype(out[c]) or pd.api.types.is_datetime64_any_dtype(out[c]):
            continue
        out[c] = out[c].map(lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "@")) else v)
    return out


def to_bytes(df, fmt, typed=False, skip=()):
    out = _typed(df, set(skip)) if typed else df.copy()
    out = _safe_text(out.rename(columns=RENAME))
    buf = BytesIO()
    if fmt == "csv":
        out.to_csv(buf, index=False, encoding="utf-8-sig")   # utf-8-sig so Excel reads accents correctly
    elif fmt == "xlsx":
        if len(out) > EXCEL_MAX_ROWS:
            raise ValueError(f"This has {len(out):,} rows, more than an Excel sheet can hold. Download it as CSV.")
        with pd.ExcelWriter(buf, engine="openpyxl", date_format="yyyy-mm-dd",
                            datetime_format="yyyy-mm-dd") as writer:
            out.to_excel(writer, index=False, sheet_name="Data")
            sheet = writer.sheets["Data"]
            sheet.freeze_panes = "A2"
            for i, col in enumerate(out.columns, start=1):
                longest = out[col].astype(str).str.len().head(200).max()
                width = max(len(str(col)), int(longest) if pd.notna(longest) else 0) + 2
                sheet.column_dimensions[get_column_letter(i)].width = min(40, width)
    else:
        raise ValueError("Unknown format.")
    return buf.getvalue()