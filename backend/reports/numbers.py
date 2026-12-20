import re

from agent.models import Step
from pipeline.models import DatasetVersion

NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
DATE = re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b")
SCALES = (1, 100, 1e-3, 1e-6, 1e-9)   # 0.42 -> 42%, 1,737,120 -> 1.7 million


def numbers_in(text):
    """Every number in a text: (as written, value, decimals). Dates are skipped."""
    out = []
    for m in NUMBER.finditer(DATE.sub(" ", text or "")):
        raw = m.group().rstrip(",")
        if not raw:
            continue
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        try:
            out.append((raw, float(raw.replace(",", "")), decimals))
        except ValueError:
            continue
    return out


def known_numbers(chat):
    texts = [s.detail.get("ai_result", "") for s in chat.steps.all()]
    for m in chat.messages.all():
        d = m.data or {}
        if d.get("kind") == "kpis":
            texts += [str(i.get("value")) for i in d.get("items", [])]
        elif d.get("kind") in ("chart", "table"):
            texts += [str(v) for row in d.get("rows", []) for v in row]
    values = {v for t in texts for _, v, _ in numbers_in(t)}
    values |= {float(n) for n in DatasetVersion.objects.values_list("row_count", flat=True)}
    return values


def _ignored(raw, value, decimals):
    if decimals == 0 and "," not in raw and (value <= 12 or 1990 <= value <= 2100):
        return True    # small counts, list numbers and years are not worth checking
    return False


def check_report(report):
    """Flag numbers in the report's text that appear in no tool result of its chat."""
    if not report.chat_id:
        report.number_check = {}
        report.save(update_fields=["number_check", "updated_at"])
        return report.number_check
    known = known_numbers(report.chat)
    flagged, checked = [], 0
    for item in report.items.all():
        for raw, value, decimals in numbers_in(item.text):
            if _ignored(raw, value, decimals):
                continue
            checked += 1
            tolerance = 10 ** -decimals
            if not any(abs(k * s - value) <= tolerance for k in known for s in SCALES):
                flagged.append({"item_id": item.id, "section": item.title, "number": raw})
    report.number_check = {"checked": checked, "flagged": flagged}
    report.save(update_fields=["number_check", "updated_at"])
    return report.number_check