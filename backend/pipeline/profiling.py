import pandas as pd

DATE_HINT = r"[/\-:]|[A-Za-z]"   # only values that look like dates are tried
TOP_N = 5
MAX_LEN = 60


def _short(v):
    v = str(v)
    return v if len(v) <= MAX_LEN else v[:MAX_LEN] + "…"




ISO_DATE = r"^\d{4}-\d{1,2}-\d{1,2}"


def parse_dates(series):
    """ISO dates (2026-10-01, Excel's format) are read year-month-day.
    Everything else that looks like a date is read day first (01/10/2026)."""
    s = series.astype(str).str.strip()
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    iso = s.str.match(ISO_DATE)
    if iso.any():
        out[iso] = pd.to_datetime(s[iso], errors="coerce", format="ISO8601")
    other = ~iso & s.str.contains(DATE_HINT, regex=True)
    if other.any():
        out[other] = pd.to_datetime(s[other], errors="coerce", dayfirst=True, format="mixed")
    return out




def profile_column(name, real, shown, is_pii):
    stripped = real.str.strip()
    filled_mask = stripped != ""
    values = stripped[filled_mask]
    n = len(values)
    out = {
        "name": name, "pii": is_pii, "filled": int(n),
        "empty": int((~filled_mask).sum()), "distinct": int(values.nunique()),
        "numeric": None, "date": None, "top_values": [],
    }
    if n == 0:
        return out

    direct = pd.to_numeric(values, errors="coerce")
    cleaned = pd.to_numeric(
        values.str.replace(",", "", regex=False).str.replace(" ", "", regex=False), errors="coerce")
    out["numeric"] = {
        "share_direct": round(float(direct.notna().mean()), 4),
        "share_after_cleanup": round(float(cleaned.notna().mean()), 4),
        "not_numeric_count": int(cleaned.isna().sum()),
    }
    if not is_pii and cleaned.notna().any():
        out["numeric"]["min"] = float(cleaned.min())
        out["numeric"]["max"] = float(cleaned.max())

    parsed = parse_dates(values)
    ok = int(parsed.notna().sum())
    out["date"] = {"share": round(ok / n, 4), "not_date_count": n - ok}
    if ok and not is_pii:
        out["date"]["min"] = parsed.min().strftime("%Y-%m-%d")
        out["date"]["max"] = parsed.max().strftime("%Y-%m-%d")

    shown_values = shown.str.strip()[filled_mask]
    out["top_values"] = [[_short(v), int(c)] for v, c in shown_values.value_counts().head(TOP_N).items()]
    return out


def build_profile(real_df, masked_df, pii_columns):
    """Stats from the real data; any value shown comes from the masked copy."""
    stripped = real_df.apply(lambda s: s.str.strip())
    blank = (stripped == "").all(axis=1)
    non_blank_idx = masked_df.index[~blank]
    sample_idx = list(dict.fromkeys(list(non_blank_idx[:3]) + list(non_blank_idx[-2:])))
    return {
        "rows": int(len(real_df)),
        "columns_count": int(real_df.shape[1]),
        "blank_rows": int(blank.sum()),
        "duplicate_rows": int(stripped[~blank].duplicated().sum()),
        "columns": [
            profile_column(col, real_df[col], masked_df[col], col in pii_columns)
            for col in real_df.columns
        ],
        "sample_rows": [{"row": int(i), "values": masked_df.loc[i].tolist()} for i in sample_idx],
    }