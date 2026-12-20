import csv
import io

import pandas as pd


def _read_csv_rows(path):
    """Read a CSV as plain text rows, even with title lines of different lengths."""
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialect = csv.Sniffer().sniff(text[:5000], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    width = max((len(r) for r in rows), default=0)
    return pd.DataFrame([r + [""] * (width - len(r)) for r in rows])


def _read_tsv_rows(path):
    """Pasted tables are saved tab-separated, so no guessing is needed."""
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    width = max((len(r) for r in rows), default=0)
    return pd.DataFrame([r + [""] * (width - len(r)) for r in rows])


def load_raw(dataset):
    """Every cell as text, no header, nothing changed. Excel: first sheet only."""
    if dataset.file_type == "paste":
        df = _read_tsv_rows(dataset.file.path)
    elif dataset.file_type == "csv":
        df = _read_csv_rows(dataset.file.path)
    else:
        df = pd.read_excel(dataset.file.path, header=None, dtype=str)
    return df.fillna("").astype(str)


def make_columns(header_values):
    """Clean column names: blanks get a name, duplicates get a number."""
    names, seen = [], {}
    for i, value in enumerate(header_values):
        name = str(value).strip() or f"column_{i + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        names.append(name)
    return names