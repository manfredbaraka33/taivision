import pandas as pd

from .masking import normalise_id
from .profiling import parse_dates

OPS = ["drop_blank_rows", "set_aside_rows_containing", "drop_duplicates", "to_number",
       "to_date", "strip_spaces", "normalise_ids", "set_aside_outside_period"]


def to_numbers(series):
    s = series.astype(str).str.strip().str.replace(",", "", regex=False).str.replace(" ", "", regex=False)
    return pd.to_numeric(s, errors="coerce")


def _fmt_num(x):
    if pd.isna(x):
        return ""
    x = float(x)
    return str(int(x)) if x.is_integer() else f"{x:.10g}"


class Cleaner:
    def __init__(self, df):
        self.df = df.copy().reset_index(drop=True)
        self.df.insert(0, "_row", [str(i) for i in range(1, len(df) + 1)])
        self.aside = []
        self.total_rows = set()
        self.totals = {}

    @property
    def data_cols(self):
        return [c for c in self.df.columns if c != "_row"]

    def _need(self, column):
        if not column or column not in self.df.columns:
            raise ValueError(f"there is no column '{column}'")

    def _set_aside(self, mask, reason, detail=None):
        rows = self.df[mask].copy()
        if rows.empty:
            return 0
        rows["_reason"] = reason
        rows["_detail"] = detail[mask] if detail is not None else ""
        self.aside.append(rows)
        self.df = self.df[~mask]
        return len(rows)

    # ----- operations -----

    def drop_blank_rows(self, **_):
        stripped = self.df[self.data_cols].apply(lambda s: s.astype(str).str.strip())
        n = self._set_aside((stripped == "").all(axis=1), "Blank row")
        return f"set aside {n:,} blank rows"

    def set_aside_rows_containing(self, text=None, column=None, total_columns=None, reason=None, **_):
        if not text:
            raise ValueError("this step needs the text to look for")
        if column:
            self._need(column)
        cols = [column] if column else self.data_cols
        mask = self.df[cols].apply(lambda s: s.astype(str).str.contains(text, case=False, regex=False)).any(axis=1)
        for c in total_columns or []:
            self._need(c)
            self.totals[c] = self.totals.get(c, 0.0) + float(to_numbers(self.df.loc[mask, c]).sum())
        if total_columns:
            self.total_rows.update(self.df.loc[mask, "_row"])
        n = self._set_aside(mask, reason or f"Contains '{text}'")
        kept = f"; their {', '.join(total_columns)} values are kept as control totals" if total_columns and n else ""
        return f"set aside {n:,} rows containing '{text}'{kept}"

    def drop_duplicates(self, columns=None, **_):
        subset = columns or self.data_cols
        for c in subset:
            self._need(c)
        keys = self.df[subset].apply(lambda s: s.astype(str).str.strip())
        dup = keys.duplicated(keep="first")
        first = self.df["_row"].groupby([keys[c] for c in subset]).transform("first")
        n = self._set_aside(dup, "Duplicate", "Same as data row " + first)
        by = "all columns" if not columns else ", ".join(columns)
        return f"set aside {n:,} duplicate rows (same {by} as an earlier row; the first copy is kept)"

    def to_number(self, column=None, on_fail="keep", **_):
        self._need(column)
        s = self.df[column].astype(str).str.strip()
        nums = to_numbers(s)
        failed = (s != "") & nums.isna()
        if on_fail == "set_aside":
            n_failed = self._set_aside(failed, f"'{column}' is not a number")
            note = f"; {n_failed:,} rows that could not convert were set aside" if n_failed else ""
        else:
            n_failed = int(failed.sum())
            note = f"; {n_failed:,} values could not convert and were left unchanged" if n_failed else ""
        s, nums = s.reindex(self.df.index), nums.reindex(self.df.index)
        self.df[column] = nums.map(_fmt_num).where(nums.notna(), s)
        return f"turned {int(nums.notna().sum()):,} values in '{column}' into plain numbers{note}"

    def to_date(self, column=None, on_fail="keep", **_):
        self._need(column)
        s = self.df[column].astype(str).str.strip()
        parsed = parse_dates(s)
        failed = (s != "") & parsed.isna()
        if on_fail == "set_aside":
            n_failed = self._set_aside(failed, f"'{column}' is not a date")
            note = f"; {n_failed:,} rows that could not be read were set aside" if n_failed else ""
        else:
            n_failed = int(failed.sum())
            note = f"; {n_failed:,} values could not be read and were left unchanged" if n_failed else ""
        s, parsed = s.reindex(self.df.index), parsed.reindex(self.df.index)
        self.df[column] = parsed.dt.strftime("%Y-%m-%d").where(parsed.notna(), s)
        return f"wrote {int(parsed.notna().sum()):,} dates in '{column}' as YYYY-MM-DD{note}"

    def strip_spaces(self, columns=None, **_):
        cols = columns or self.data_cols
        for c in cols:
            self._need(c)
            self.df[c] = self.df[c].astype(str).map(lambda v: " ".join(v.split()))
        return f"trimmed extra spaces in {len(cols)} columns"

    def normalise_ids(self, column=None, **_):
        self._need(column)
        self.df[column] = self.df[column].map(normalise_id)
        return f"standardised the IDs in '{column}'"

    def set_aside_outside_period(self, column=None, start=None, end=None, **_):
        self._need(column)
        if not start or not end:
            raise ValueError("this step needs a start and an end date")
        parsed = parse_dates(self.df[column]).dt.normalize()
        mask = parsed.notna() & ((parsed < pd.Timestamp(start)) | (parsed > pd.Timestamp(end)))
        n = self._set_aside(mask, f"Dated outside {start} to {end}")
        return f"set aside {n:,} rows dated outside {start} to {end}"

    # ----- results -----

    def apply(self, step):
        op = step.get("op")
        if op not in OPS:
            raise ValueError(f"unknown cleaning step '{op}'")
        return getattr(self, op)(**{k: v for k, v in step.items() if k != "op"})

    def result(self):
        clean = self.df.reset_index(drop=True)
        cols = list(self.df.columns) + ["_reason", "_detail"]
        aside = pd.concat(self.aside, ignore_index=True) if self.aside else pd.DataFrame(columns=cols)
        checks = []
        for c, total in self.totals.items():
            clean_sum = float(to_numbers(clean[c]).sum())
            others = aside[~aside["_row"].isin(self.total_rows)]
            aside_sum = float(to_numbers(others[c]).sum()) if len(others) else 0.0
            checks.append({"column": c, "total_row": total, "clean": clean_sum, "set_aside": aside_sum,
                           "ok": abs(clean_sum + aside_sum - total) < 0.5})
        return clean, aside, checks


def describe_step(step):
    op, c = step.get("op"), step.get("column")
    labels = {
        "drop_blank_rows": "Set aside blank rows",
        "set_aside_rows_containing": f"Set aside rows containing “{step.get('text')}”"
            + (f" and use them to check the totals of {', '.join(step['total_columns'])}" if step.get("total_columns") else ""),
        "drop_duplicates": "Set aside duplicate rows" + (f" (same {', '.join(step['columns'])})" if step.get("columns") else ""),
        "to_number": f"Turn “{c}” into plain numbers",
        "to_date": f"Read “{c}” as dates",
        "strip_spaces": "Trim extra spaces",
        "normalise_ids": f"Standardise the IDs in “{c}”",
        "set_aside_outside_period": f"Set aside rows where “{c}” is outside {step.get('start')} to {step.get('end')}",
    }
    label = labels.get(op, f"Unknown step “{op}”")
    return f"{label}. {step['reason']}" if step.get("reason") else label


def run_plan(df, steps, excluded=()):
    cleaner = Cleaner(df)
    log = []
    for i, step in enumerate(steps):
        label = describe_step(step)
        if i in excluded:
            log.append({"step": label, "result": "Skipped: you unticked this step."})
            continue
        try:
            outcome = cleaner.apply(step)
        except ValueError as e:
            outcome = f"Not done: {e}."
        log.append({"step": label, "result": outcome[0].upper() + outcome[1:]})
    clean, aside, checks = cleaner.result()
    return clean, aside, checks, log


def preview_plan(df, steps):
    """Dry run on the real data, so the plan card can say what each step will do."""
    _, _, _, log = run_plan(df, steps)
    return [{"label": e["step"], "affects": e["result"]} for e in log]