import json
import re
from pathlib import Path

import pandas as pd
from django.db.models import Q

from pipeline.cleaning import OPS, preview_plan, run_plan
from pipeline.models import Dataset, DatasetVersion
from pipeline.sandbox import run_code as sandbox_run
from pipeline.storage import save_version
from . import checks
from .merge import check_merge
from .privacy import current_step, pii_map
from reports.models import Report, ReportItem
from reports.numbers import check_report
from .models import Memory, Message
from .charts import render_chart

AI_LIMIT = 8000
VERSIONS = ["original", "clean", "set_aside"]
VERSION_WORDS = {"original": "original", "clean": "cleaned", "set_aside": "set-aside rows"}


class ToolError(Exception):
    """A problem the AI should read and fix, e.g. a code error or a missing column."""


def _cut(text, limit=AI_LIMIT):
    return text if len(text) <= limit else text[:limit] + f"\n… cut at {limit:,} characters."


def _dataset(dataset_id):
    ds = Dataset.objects.filter(pk=dataset_id, status=Dataset.Status.PROCESSED).first()
    if not ds:
        raise ToolError(f"There is no dataset with id {dataset_id} in the library.")
    return ds


def _version(dataset_id, version):
    v = (DatasetVersion.objects.select_related("dataset")
         .filter(dataset_id=dataset_id, kind=version).first())
    if not v or not Path(v.masked_parquet_path).exists():
        raise ToolError(f"Dataset {dataset_id} has no '{version}' version. Check the library for its versions.")
    return v


def _refs(inp):
    if inp.get("datasets"):
        return inp["datasets"]
    refs = []
    for key in ("left", "right"):
        if isinstance(inp.get(key), dict):
            refs.append(inp[key])
    if "dataset_id" in inp:
        refs.append({"dataset_id": inp["dataset_id"], "version": inp.get("version", "original")})
    return refs


def describe_data(inp):
    """Plain-language 'Data used' line for the step card."""
    parts = []
    for r in _refs(inp):
        v = (DatasetVersion.objects.select_related("dataset")
             .filter(dataset_id=r.get("dataset_id"), kind=r.get("version")).first())
        parts.append(f"{v.dataset.title} ({VERSION_WORDS[v.kind]}, {v.row_count:,} rows)" if v
                     else f"dataset {r.get('dataset_id')} ({r.get('version')})")
    return "; ".join(parts)


def _run(inp):
    """Run code in the sandbox on the REAL data of the listed datasets. Raises ToolError on any failure."""
    refs = _refs(inp)
    if not refs:
        raise ToolError("List at least one dataset in 'datasets'.")
    files = {}
    for r in refs:
        v = _version(r["dataset_id"], r["version"])
        if not Path(v.parquet_path).exists():
            raise ToolError(f"The saved data for dataset {r['dataset_id']} ({r['version']}) is missing.")
        files[f"df_{r['dataset_id']}_{r['version']}"] = v.parquet_path

    codes = {}
    for real, code in pii_map(refs).items():
        codes.setdefault(code, real)

    res = sandbox_run(inp.get("code", ""), files, codes)
    if res["status"] == "rejected":
        raise ToolError("The safety check blocked this code:\n" + "\n".join(res["problems"]))
    if res["status"] == "timeout":
        raise ToolError(res["message"] + " Make the code faster, or work on fewer rows.")
    if res["status"] == "error":
        before = f"\nOutput before the error:\n{res['stdout']}" if res["stdout"] else ""
        raise ToolError(f"The code failed:\n{res['stderr']}{before}")

    step = current_step.get()
    if step and res.get("files"):
        Message.objects.create(chat=step.chat, role=Message.Role.ASSISTANT, content="",
                               data={"kind": "files", "job": res["job"], "files": res["files"]})
    return res


def _table_text(columns, rows, limit=50):
    return pd.DataFrame(rows[:limit], columns=columns).to_string(index=False)


# ---------- tools: each returns (text for the AI, text for the user) ----------

def tool_get_profile(inp, step=None):
    v = _version(inp["dataset_id"], inp["version"])
    summary = f"Read the profile of {v.dataset.title}: {len(v.profile['columns'])} columns, {v.row_count:,} rows."
    return _cut(json.dumps(v.profile, ensure_ascii=False), 15000), summary


def tool_quick_check(inp, step=None):
    v = _version(inp["dataset_id"], inp["version"])
    df = pd.read_parquet(v.masked_parquet_path)
    check, column, text = inp.get("check"), inp.get("column"), inp.get("text")
    try:
        if check in ("failed_numbers", "failed_dates", "value_counts") and not column:
            raise ValueError(f"The {check} check needs a column.")
        if check == "failed_numbers":
            out = checks.failed_numbers(df, column)
        elif check == "failed_dates":
            out = checks.failed_dates(df, column)
        elif check == "value_counts":
            out = checks.value_counts(df, column)
        elif check == "find_rows":
            if not text:
                raise ValueError("The find_rows check needs the text to look for.")
            out = checks.find_rows(df, text, column)
        else:
            raise ValueError(f"Unknown check '{check}'.")
    except ValueError as e:
        raise ToolError(str(e)) from e
    return _cut(out), _cut(out, 3000)


def tool_run_code(inp, step=None):
    res = _run(inp)
    out = res["stdout"] or "(The code ran but printed nothing. Use print() to see results.)"
    if res.get("files"):
        out += "\n\nFiles saved and shown to the user as downloads: " + ", ".join(
            f"{f['name']} ({f['size']:,} bytes)" for f in res["files"])
    return _cut(out), _cut(out, 4000)


def preview_clean(inp):
    ds = _dataset(inp["dataset_id"])
    original = ds.version("original")
    return preview_plan(pd.read_parquet(original.parquet_path), inp.get("steps") or [])


def tool_clean_data(inp, step=None):
    ds = _dataset(inp["dataset_id"])
    steps = inp.get("steps") or []
    if not steps:
        raise ToolError("The cleaning plan has no steps.")
    excluded = set((step.detail.get("excluded") if step else None) or [])
    original = ds.version("original")
    clean, aside, totals, log = run_plan(pd.read_parquet(original.parquet_path), steps, excluded)

    reasons = aside["_reason"].value_counts() if len(aside) else pd.Series(dtype=int)
    save_version(ds, DatasetVersion.Kind.CLEAN, clean, ds.pii_columns, notes=log)
    save_version(ds, DatasetVersion.Kind.SET_ASIDE, aside, ds.pii_columns,
                 notes=[{"reason": r, "rows": int(n)} for r, n in reasons.items()])

    lines = [f"Cleaned {ds.title} (id {ds.pk}). Steps:"]
    lines += [f"- {e['step']}: {e['result']}" for e in log]
    lines.append(f"Clean version: {len(clean):,} rows. Set aside: {len(aside):,} rows"
                 + (" (" + "; ".join(f"{r}: {n:,}" for r, n in reasons.items()) + ")" if len(reasons) else "") + ".")
    for t in totals:
        together = t["clean"] + t["set_aside"]
        lines.append(f"Total check for '{t['column']}': the TOTAL row says {t['total_row']:,.2f}; clean rows sum to "
                     f"{t['clean']:,.2f}; set-aside data rows sum to {t['set_aside']:,.2f}; together {together:,.2f}: "
                     + ("MATCHES." if t["ok"] else "DOES NOT MATCH. Stop and tell the user before analysing."))
    lines.append("In the clean version, number columns hold plain digits and dates are YYYY-MM-DD, still stored "
                 "as text. Both new versions have a _row column (the row number in the original data); "
                 "set_aside also has _reason and _detail.")
    if step:
        Message.objects.create(chat=step.chat, role=Message.Role.ASSISTANT, content="",
                               data={"kind": "dataset", "dataset_id": ds.pk, "title": ds.title,
                                     "versions": {"clean": len(clean), "set_aside": len(aside)}})
        lines.append("The user can download the clean and set-aside data as CSV or Excel from the card shown in "
                     "the chat, and from the dataset's page in the Library.")
    text = "\n".join(lines)
    return text, text


def tool_merge_check(inp, step=None):
    lv = _version(inp["left"]["dataset_id"], inp["left"]["version"])
    rv = _version(inp["right"]["dataset_id"], inp["right"]["version"])
    try:
        text = check_merge(
            pd.read_parquet(lv.masked_parquet_path), pd.read_parquet(rv.masked_parquet_path),
            inp["left_key"], inp["right_key"], inp.get("relationship", "many_to_one"), inp.get("how", "left"),
            lv.dataset.title, rv.dataset.title,
            (lv.dataset.period_start, lv.dataset.period_end), (rv.dataset.period_start, rv.dataset.period_end))
    except ValueError as e:
        raise ToolError(str(e)) from e
    return text, text


def tool_show_result(inp, step=None):
    kind, title = inp.get("kind"), inp.get("title", "")
    res = _run(inp)
    result = res.get("result")
    if result is None:
        raise ToolError("The code must put what to show in a variable named `result`.")

    if kind == "kpis":
        if result["type"] != "dict":
            raise ToolError("For kpis, `result` must be a dict of label to number.")
        items = [{"label": k, "value": v} for k, v in result["items"].items()][:8]
        data = {"kind": "kpis", "title": title, "items": items}
        ai = "Shown to the user as KPI tiles:\n" + "\n".join(f"- {i['label']}: {i['value']}" for i in items)
    elif kind in ("chart", "table"):
        if result["type"] != "table":
            raise ToolError("For a chart or table, `result` must be a DataFrame or Series.")
        cols, rows = result["columns"], result["rows"]
        if kind == "chart":
            x = inp.get("x") or cols[0]
            y = inp.get("y") or [c for c in cols if c != x][:3]
            missing = [c for c in [x, *y] if c not in cols]
            if missing:
                raise ToolError(f"Columns {missing} are not in result. Result columns: {cols}")
            chart_type = inp.get("chart_type", "bar")
            image = render_chart(chart_type, x, y, cols, rows[:200])
            data = {"kind": "chart", "title": title, "columns": cols, "rows": rows[:200], "image": image,
                    "chart": {"type": chart_type, "x": x, "y": y}}
        else:
            data = {"kind": "table", "title": title, "columns": cols, "rows": rows[:200]}
        ai = f"Shown to the user as a {kind}. The numbers:\n{_table_text(cols, rows)}"
    else:
        raise ToolError("kind must be kpis, chart or table.")

    if step:
        shown = Message.objects.create(chat=step.chat, role=Message.Role.ASSISTANT,
                                       content=inp.get("caption", ""), data=data)
        ai += f"\n(result_id {shown.id}: use this id if the result goes into a report.)"
    return _cut(ai), f"Shown as {kind}."


def tool_reconcile(inp, step=None):
    res = _run(inp)
    result = res.get("result")
    if not result or result["type"] != "dict":
        raise ToolError("`result` must be a dict: {'check name': [expected, actual], ...}.")
    tolerance = float(inp.get("tolerance", 0.5))
    lines, failed = [], 0
    for name, pair in result["items"].items():
        if not isinstance(pair, list) or len(pair) != 2:
            raise ToolError(f"'{name}' must be [expected, actual].")
        expected, actual = pair
        try:
            ok = abs(float(expected) - float(actual)) <= tolerance
        except (TypeError, ValueError):
            ok = expected == actual
        failed += not ok
        lines.append(f"- {name}: expected {expected}, got {actual}: {'PASS' if ok else 'FAIL'}")
    head = "All checks pass." if not failed else f"{failed} check(s) FAILED. Stop and tell the user before going on."
    text = head + "\n" + "\n".join(lines)
    return text, text


def tool_remember(inp, step=None):
    summary = str(inp.get("summary", "")).strip()
    if not summary:
        raise ToolError("Write the finding in 'summary'.")
    Memory.objects.create(text=summary[:1000], dataset_ids=inp.get("dataset_ids") or [],
                          chat=step.chat if step else None)
    return "Saved to memory.", f"Remembered: {summary}"


def tool_search_memory(inp, step=None):
    words = [w for w in re.findall(r"\w+", str(inp.get("query", "")).lower()) if len(w) > 2]
    if not words:
        raise ToolError("Give a few words to search for.")
    q = Q()
    for w in words:
        q |= Q(text__icontains=w)
    hits = sorted(Memory.objects.filter(q)[:200],
                  key=lambda m: sum(w in m.text.lower() for w in words), reverse=True)[:10]
    if not hits:
        return "No saved findings match.", "Nothing found in memory."
    text = "\n".join(f"- [{m.created_at:%Y-%m-%d}] {m.text} (datasets {m.dataset_ids})" for m in hits)
    return text, text


SECTION_WORDS = {"text": "Written section", "kpis": "Key figures", "chart": "Chart", "table": "Table"}


def preview_propose(inp):
    return [{"label": f"{SECTION_WORDS.get(s.get('type'), 'Section')}: {s.get('heading', '')}",
             "affects": s.get("description", "")} for s in inp.get("sections") or []]


def tool_propose_report(inp, step=None):
    sections = inp.get("sections") or []
    excluded = set((step.detail.get("excluded") if step else None) or [])
    keep = [s for i, s in enumerate(sections) if i not in excluded]
    drop = [s for i, s in enumerate(sections) if i in excluded]
    if not keep:
        text = "The user removed every section. Ask what they want in the report."
        return text, text
    lines = [f"The user approved {len(keep)} sections for the report “{inp.get('report_title', 'Report')}”, in this order:"]
    lines += [f"{i}. [{s.get('type')}] {s.get('heading')}" for i, s in enumerate(keep, 1)]
    if drop:
        lines.append("Removed by the user: " + "; ".join(str(s.get("heading")) for s in drop) + ".")
    lines.append("Next: run show_result for each approved kpis, chart and table section (each returns a result_id), "
                 "then call build_report with all approved sections in order. Follow any reply the user added.")
    text = "\n".join(lines)
    return text, text


def tool_build_report(inp, step=None):
    if not step:
        raise ToolError("A report can only be built inside a chat.")
    sections = inp.get("sections") or []
    if not sections:
        raise ToolError("List the sections of the report.")
    chat = step.chat

    items = []
    for i, s in enumerate(sections, 1):
        if s.get("type") == "text":
            items.append({"kind": "text", "title": s.get("heading", ""), "data": {}, "text": s.get("text", "")})
        elif s.get("type") == "result":
            msg = Message.objects.filter(pk=s.get("result_id"), chat=chat).first()
            kind = (msg.data or {}).get("kind") if msg else None
            if kind not in ("kpis", "chart", "table"):
                raise ToolError(f"Section {i} (“{s.get('heading', '')}”): result_id {s.get('result_id')} is not a "
                                "result from this chat. Use the result_id that show_result returned.")
            items.append({"kind": kind, "title": s.get("heading") or msg.data.get("title", ""),
                          "data": msg.data, "text": s.get("note") or msg.content})
        else:
            raise ToolError(f"Section {i}: type must be 'text' or 'result'.")

    title = (inp.get("report_title") or "Untitled report")[:200]
    report = Report.objects.filter(pk=inp["report_id"], chat=chat).first() if inp.get("report_id") else None
    if report:
        report.items.all().delete()
        report.title = title
        report.save()
    else:
        report = Report.objects.create(title=title, chat=chat)
    ReportItem.objects.bulk_create([ReportItem(report=report, position=i, **it) for i, it in enumerate(items)])

    check = check_report(report)
    flagged = check.get("flagged", [])
    Message.objects.create(chat=chat, role=Message.Role.ASSISTANT, content="",
                           data={"kind": "report", "report_id": report.id, "title": report.title,
                                 "sections": len(items), "flagged": len(flagged)})

    lines = [f"Report “{report.title}” (report_id {report.id}) is built with {len(items)} sections and shown "
             "to the user with Open and download buttons."]
    if flagged:
        lines.append(f"Number check: {len(flagged)} of {check['checked']} numbers in your text were NOT found in any "
                     "tool result: " + ", ".join(f"{f['number']} (in “{f['section']}”)" for f in flagged[:15])
                     + f". Tell the user, and offer to rebuild with report_id {report.id} and corrected text.")
    else:
        lines.append(f"Number check: all {check.get('checked', 0)} numbers in your text appear in tool results.")
    text = "\n".join(lines)
    return text, f"Built the report “{report.title}”."


# ---------- what the AI sees ----------

COMMON = {
    "title": {"type": "string", "description": "What you are doing, in plain words, at most 10 words. Shown to the user."},
    "why": {"type": "string", "description": "One plain sentence: why this step helps. Shown to the user."},
}
DATASET_REF = {
    "type": "object",
    "properties": {"dataset_id": {"type": "integer"}, "version": {"type": "string", "enum": VERSIONS}},
    "required": ["dataset_id", "version"],
}
CODE_INPUT = {
    "datasets": {"type": "array", "items": DATASET_REF, "minItems": 1},
    "code": {"type": "string"},
}
CLEAN_STEP = {
    "type": "object",
    "properties": {
        "op": {"type": "string", "enum": OPS},
        "column": {"type": "string"},
        "columns": {"type": "array", "items": {"type": "string"}},
        "text": {"type": "string"},
        "total_columns": {"type": "array", "items": {"type": "string"},
                          "description": "For set_aside_rows_containing on TOTAL rows: number columns whose values in those rows become control totals."},
        "on_fail": {"type": "string", "enum": ["keep", "set_aside"]},
        "start": {"type": "string", "description": "YYYY-MM-DD"},
        "end": {"type": "string", "description": "YYYY-MM-DD"},
        "reason": {"type": "string", "description": "Plain words: why this step is needed."},
    },
    "required": ["op"],
}

TOOL_SCHEMAS = [
    {
        "name": "get_profile",
        "description": "Read the full column profile of one dataset version: filled and empty counts, distinct values, share that converts to numbers or dates, ranges, top values, blank and duplicate rows, 5 sample rows. Free, no permission needed.",
        "input_schema": {"type": "object",
                         "properties": {"dataset_id": {"type": "integer"}, "version": {"type": "string", "enum": VERSIONS}, **COMMON},
                         "required": ["dataset_id", "version", "title", "why"]},
    },
    {
        "name": "quick_check",
        "description": "Ready-made check on one dataset version. Free, no permission needed. failed_numbers / failed_dates: values in a column that do not convert, with counts and example rows. value_counts: every distinct value with its count. find_rows: rows containing some text (e.g. TOTAL, JUMLA), in one column or anywhere.",
        "input_schema": {"type": "object",
                         "properties": {"dataset_id": {"type": "integer"}, "version": {"type": "string", "enum": VERSIONS},
                                        "check": {"type": "string", "enum": ["failed_numbers", "failed_dates", "value_counts", "find_rows"]},
                                        "column": {"type": "string"}, "text": {"type": "string"}, **COMMON},
                         "required": ["dataset_id", "version", "check", "title", "why"]},
    },
    {
        "name": "run_code",
        "description": "Run pandas code in the sandbox on masked data. Needs permission. Each listed dataset version is preloaded as df_<id>_<version>. Print what you need to see; output over 8,000 characters is cut.",
        "input_schema": {"type": "object",
                         "properties": {"purpose": {"type": "string", "enum": ["inspect", "analyse"]}, **CODE_INPUT,
                                        "affects": {"type": "string", "description": "Optional: what the code reads, e.g. '307 visits in October'."},
                                        **COMMON},
                         "required": ["purpose", "datasets", "code", "title", "why"]},
    },
    {
        "name": "clean_data",
        "description": "Propose a cleaning plan for one dataset. Needs permission: the user sees each step with what it will change, and can untick steps. TaiVision's own code applies the plan to the ORIGINAL version and saves two new versions: clean, and set_aside (removed rows with reasons). Nothing is deleted. Steps run in order. Ops: drop_blank_rows; set_aside_rows_containing (text, optional column, optional total_columns to keep TOTAL-row values as control totals that get reconciled); drop_duplicates (optional columns; default all columns); to_number (column; on_fail keep or set_aside); to_date (column; on_fail); strip_spaces (optional columns); normalise_ids (column); set_aside_outside_period (column, start, end). Clean only what the user's question needs.",
        "input_schema": {"type": "object",
                         "properties": {"dataset_id": {"type": "integer"},
                                        "steps": {"type": "array", "items": CLEAN_STEP, "minItems": 1}, **COMMON},
                         "required": ["dataset_id", "steps", "title", "why"]},
    },
    {
        "name": "merge_check",
        "description": "Check a merge between two dataset versions BEFORE using it in code. Needs permission. Reports match rates, empty and repeated keys, whether the relationship you expect holds, rows before and after, whether number totals grow (rows multiplying), and whether the periods overlap. Masked codes match across datasets.",
        "input_schema": {"type": "object",
                         "properties": {"left": DATASET_REF, "right": DATASET_REF,
                                        "left_key": {"type": "string"}, "right_key": {"type": "string"},
                                        "relationship": {"type": "string", "enum": ["one_to_one", "one_to_many", "many_to_one", "many_to_many"]},
                                        "how": {"type": "string", "enum": ["inner", "left", "outer"]}, **COMMON},
                         "required": ["left", "right", "left_key", "right_key", "relationship", "how", "title", "why"]},
    },
    {
        "name": "show_result",
        "description": "Run code and show its `result` to the user as KPI tiles, a chart or a table. Needs permission. The code must assign `result`: for kpis a dict of label to number (up to 8, put units in the label, e.g. 'Revenue (TZS)'); for chart or table a DataFrame (or Series). For charts: x is the category or date column, y is up to 3 number columns; chart_type bar (vertical), hbar (horizontal, best for rankings) or line (trends over time). Prefer this for the main numbers of an answer.",
        "input_schema": {"type": "object",
                         "properties": {"kind": {"type": "string", "enum": ["kpis", "chart", "table"]}, **CODE_INPUT,
                                        "chart_type": {"type": "string", "enum": ["bar", "hbar", "line"]},
                                        "x": {"type": "string"}, "y": {"type": "array", "items": {"type": "string"}},
                                        "caption": {"type": "string", "description": "Optional one-sentence takeaway shown under it."},
                                        **COMMON},
                         "required": ["kind", "datasets", "code", "title", "why"]},
    },
    {
        "name": "reconcile",
        "description": "Check that numbers that should agree do agree. Needs permission. The code must assign `result` = {'check name': [expected, actual], ...}. Each pair passes if the difference is within tolerance (default 0.5).",
        "input_schema": {"type": "object",
                         "properties": {**CODE_INPUT, "tolerance": {"type": "number"}, **COMMON},
                         "required": ["datasets", "code", "title", "why"]},
    },
    {
        "name": "remember",
        "description": "Save one finding worth keeping for future chats. Free. Write one sentence with the period, the dataset and data version, and the numbers, e.g. 'October 2026 (Revenue Oct, clean): NHIF was 42% of revenue, TZS 1,737,120 of 4,136,000.'",
        "input_schema": {"type": "object",
                         "properties": {"summary": {"type": "string"}, "dataset_ids": {"type": "array", "items": {"type": "integer"}}, **COMMON},
                         "required": ["summary", "title", "why"]},
    },
    {
        "name": "search_memory",
        "description": "Search findings saved in earlier chats by keywords. Free.",
        "input_schema": {"type": "object",
                         "properties": {"query": {"type": "string"}, **COMMON},
                         "required": ["query", "title", "why"]},
    },
    {
        "name": "propose_report",
        "description": "Propose the sections of a report BEFORE building it. Needs the user's approval: they see each section with a checkbox and can reply with changes. Section types: kpis (key figures), chart, table, text (written summary, findings or caveats). Usually 4 to 7 sections: a text summary first, then the numbers and charts that answer the request, then caveats. Suggest charts that fit the request. Never build a report without an approved proposal.",
        "input_schema": {"type": "object",
                         "properties": {"report_title": {"type": "string"},
                                        "sections": {"type": "array", "minItems": 1,
                                                     "items": {"type": "object",
                                                               "properties": {"type": {"type": "string", "enum": ["text", "kpis", "chart", "table"]},
                                                                              "heading": {"type": "string"},
                                                                              "description": {"type": "string", "description": "One plain sentence: what this section shows."}},
                                                               "required": ["type", "heading", "description"]}},
                                        **COMMON},
                         "required": ["report_title", "sections", "title", "why"]},
    },
    {
        "name": "build_report",
        "description": "Build the approved report. Free. Give every approved section in order. A result section points to a result_id returned by show_result and may carry a short note shown under it. A text section holds text you write (Markdown: lines starting with - are bullets). Every number in text must be copied exactly from tool results; TaiVision checks them. Pass report_id to rebuild an existing report instead of making a new one.",
        "input_schema": {"type": "object",
                         "properties": {"report_title": {"type": "string"}, "report_id": {"type": "integer"},
                                        "sections": {"type": "array", "minItems": 1,
                                                     "items": {"type": "object",
                                                               "properties": {"type": {"type": "string", "enum": ["text", "result"]},
                                                                              "heading": {"type": "string"},
                                                                              "text": {"type": "string"},
                                                                              "result_id": {"type": "integer"},
                                                                              "note": {"type": "string"}},
                                                               "required": ["type", "heading"]}},
                                        **COMMON},
                         "required": ["report_title", "sections", "title", "why"]},
    },
]

# name -> (function, needs permission, preview for the card or None)
REGISTRY = {
    "get_profile": (tool_get_profile, False, None),
    "quick_check": (tool_quick_check, False, None),
    "run_code": (tool_run_code, True, None),
    "clean_data": (tool_clean_data, True, preview_clean),
    "merge_check": (tool_merge_check, True, None),
    "show_result": (tool_show_result, True, None),
    "reconcile": (tool_reconcile, True, None),
    "remember": (tool_remember, False, None),
    "search_memory": (tool_search_memory, False, None),
    "propose_report": (tool_propose_report, True, preview_propose),
    "build_report": (tool_build_report, False, None),
}