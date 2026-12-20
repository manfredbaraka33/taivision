import pandas as pd

from pipeline.profiling import parse_dates


def _column(df, column):
    if column not in df.columns:
        raise ValueError(f"There is no column '{column}'. Columns are: {', '.join(df.columns)}")
    return df[column].astype(str).str.strip()


def _examples(series, value, n=5):
    rows = series.index[series == value][:n]
    return ", ".join(str(i + 1) for i in rows)


def failed_numbers(df, column):
    s = _column(df, column)
    filled = s[s != ""]
    converted = pd.to_numeric(filled.str.replace(",", "", regex=False).str.replace(" ", "", regex=False), errors="coerce")
    bad = filled[converted.isna()]
    if bad.empty:
        return f"All {len(filled):,} filled values in '{column}' convert to numbers (after removing commas)."
    lines = [f"{len(bad):,} of {len(filled):,} filled values in '{column}' do not convert to numbers:"]
    for value, count in bad.value_counts().head(20).items():
        lines.append(f"  {value!r}: {count:,} rows (for example data rows {_examples(bad, value)})")
    return "\n".join(lines)


def failed_dates(df, column):
    s = _column(df, column)
    filled = s[s != ""]
    parsed = parse_dates(filled)
    
    bad = filled[parsed.isna()]
    ok = parsed.dropna()
    head = f"{len(ok):,} of {len(filled):,} filled values in '{column}' are dates"
    if len(ok):
        head += f", from {ok.min():%Y-%m-%d} to {ok.max():%Y-%m-%d}"
    if bad.empty:
        return head + "."
    lines = [head + f". {len(bad):,} are not:"]
    for value, count in bad.value_counts().head(20).items():
        lines.append(f"  {value!r}: {count:,} rows (for example data rows {_examples(bad, value)})")
    return "\n".join(lines)


def value_counts(df, column, limit=50):
    vc = _column(df, column).replace("", "(blank)").value_counts()
    shown = min(limit, len(vc))
    return f"'{column}' has {len(vc):,} distinct values. Top {shown}:\n{vc.head(limit).to_string()}"


def find_rows(df, text, column=None, limit=20):
    if column:
        mask = _column(df, column).str.contains(text, case=False, regex=False)
    else:
        mask = df.astype(str).apply(lambda s: s.str.contains(text, case=False, regex=False)).any(axis=1)
    hits = df[mask]
    where = f" in '{column}'" if column else ""
    if hits.empty:
        return f"No rows contain {text!r}{where}."
    shown = hits.head(limit).copy()
    shown.index = shown.index + 1
    return f"{len(hits):,} rows contain {text!r}{where} (data row numbers on the left):\n{shown.to_string()}"