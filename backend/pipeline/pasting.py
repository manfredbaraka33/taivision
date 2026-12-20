import csv
import re
from collections import Counter
from html.parser import HTMLParser

MAX_TABLES = 10
MAX_COLS = 200
MAX_ROWS = 50_000


def _clean(cell):
    return " ".join(str(cell).split())


def _pad(rows):
    width = min(max((len(r) for r in rows), default=0), MAX_COLS)
    return [(r + [""] * width)[:width] for r in rows]


def _trim(rows):
    """Drop empty rows at the top and bottom."""
    while rows and not any(rows[0]):
        rows = rows[1:]
    while rows and not any(rows[-1]):
        rows = rows[:-1]
    return rows


def _fits(rows, min_rows):
    """True when most non-empty rows have the same number of cells (two or more)."""
    filled = [r for r in rows if any(r)]
    if len(filled) < min_rows:
        return False
    width, count = Counter(len(r) for r in filled).most_common(1)[0]
    return width >= 2 and count >= min_rows and count / len(filled) >= 0.6


def _numeric_enough(rows):
    """Weak methods (spaces, commas) must show numbers, so ordinary sentences are not mistaken for tables."""
    cells = [c for r in rows for c in r if c]
    return bool(cells) and sum(any(ch.isdigit() for ch in c) for c in cells) / len(cells) >= 0.2


# ---------- copied from Excel, Word or a web page: the clipboard's HTML version ----------

class _TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self._stack = []

    @staticmethod
    def _close_cell(t):
        if t["cell"] is not None:
            t["row"].append(" ".join("".join(t["cell"]).split()))
            t["row"].extend([""] * (t["span"] - 1))
            t["cell"] = None

    def _close_row(self, t):
        self._close_cell(t)
        if t["row"] is not None:
            t["rows"].append(t["row"])
            t["row"] = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._stack.append({"rows": [], "row": None, "cell": None, "span": 1})
            return
        if not self._stack:
            return
        t = self._stack[-1]
        if tag == "tr":
            self._close_row(t)
            t["row"] = []
        elif tag in ("td", "th"):
            self._close_cell(t)
            if t["row"] is None:
                t["row"] = []
            try:
                t["span"] = max(1, min(int(dict(attrs).get("colspan") or 1), 50))
            except ValueError:
                t["span"] = 1
            t["cell"] = []
        elif tag == "br" and t["cell"] is not None:
            t["cell"].append(" ")

    def handle_endtag(self, tag):
        if not self._stack:
            return
        t = self._stack[-1]
        if tag in ("td", "th"):
            self._close_cell(t)
        elif tag == "tr":
            self._close_row(t)
        elif tag == "table":
            self._close_row(t)
            done = self._stack.pop()
            if done["rows"]:
                self.tables.append(done["rows"])

    def handle_data(self, data):
        if self._stack and self._stack[-1]["cell"] is not None:
            self._stack[-1]["cell"].append(data)


# ---------- plain text ----------

def _markdown(lines):
    piped = [l for l in lines if l.strip().startswith("|")]
    if len(piped) < 2 or len(piped) / len(lines) < 0.6:
        return None
    rows = []
    for l in lines:
        s = l.strip()
        if not s.startswith("|"):
            rows.append([_clean(s)])
            continue
        cells = [_clean(c) for c in s.strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue    # the |---|---| line
        rows.append(cells)
    return rows


def _split_tabs(line):
    return [_clean(c) for c in line.split("\t")]


def _split_spaces(line):
    return [_clean(c) for c in re.split(r"\s{2,}", line.strip())]


def _split_delim(delim):
    def split(line):
        try:
            return [_clean(c) for c in next(csv.reader([line], delimiter=delim))]
        except (csv.Error, StopIteration):
            return [_clean(line)]
    return split


def _table_from_block(lines):
    rows = _markdown(lines)
    if rows and _fits(rows, 2):
        return "markdown", rows
    for method, split, min_rows, need_digits in (
        ("tabs", _split_tabs, 2, False),
        ("spaces", _split_spaces, 3, True),
        ("delimited", _split_delim(";"), 3, True),
        ("delimited", _split_delim("|"), 3, True),
        ("delimited", _split_delim(","), 3, True),
    ):
        if method == "tabs" and not any("\t" in l for l in lines):
            continue
        rows = [split(l) for l in lines]
        if _fits(rows, min_rows) and (not need_digits or _numeric_enough(rows)):
            return method, rows
    return None


def find_tables(text="", html=""):
    """Find tables in pasted content. Returns [{method, rows, n_rows, n_cols}]."""
    found = []

    if html and "<table" in html.lower():
        parser = _TableParser()
        try:
            parser.feed(html)
            parser.close()
        except Exception:
            pass
        for rows in parser.tables:
            rows = _trim(_pad(rows))
            if len(rows) >= 2 and len(rows[0]) >= 2:
                found.append(("html", rows))

    if not found and text.strip():
        blocks, current = [], []
        for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            if not line.strip() and "\t" not in line:     # a truly empty line separates tables
                if current:
                    blocks.append(current)
                    current = []
            else:
                current.append(line)
        if current:
            blocks.append(current)
        for lines in blocks:
            hit = _table_from_block(lines)
            if hit:
                method, rows = hit
                rows = _trim(_pad(rows))
                if len(rows) >= 2:
                    found.append((method, rows))

    return [{"method": m, "rows": r, "n_rows": len(r), "n_cols": len(r[0])}
            for m, r in found[:MAX_TABLES] if len(r) <= MAX_ROWS]