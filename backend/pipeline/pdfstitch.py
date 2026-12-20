"""Join PDF tables that run across several pages (rows may be cut by a page break)."""
import re

LINE_TOL = 3          # words whose tops differ by less than this are on one line
CELL_GAP = 10         # a gap wider than this (points) between words starts a new header cell
HEADER_WRAP = 11      # a line this close under the header is the header's second line
EDGE = 0.08           # top / bottom 8% of a page is "margin"
HEADER_GAP = 16       # a header stands apart from the line above it; a wrapped row does not
MIN_COLS = 3
PAGE_NO = re.compile(r"^\s*page\s+\d+\s*(of|/)\s*\d+\s*$", re.I)


def _lines(page):
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
    lines = []
    for w in sorted(words, key=lambda w: w["top"]):
        if lines and abs(lines[-1]["top"] - w["top"]) < LINE_TOL:
            lines[-1]["words"].append(w)
        else:
            lines.append({"top": w["top"], "words": [w]})
    for ln in lines:
        ln["words"].sort(key=lambda w: w["x0"])
        ln["text"] = " ".join(w["text"] for w in ln["words"])
    return lines


def _margin_noise(pages_lines, heights):
    """Texts (digits ignored) found in the page margins on at least half of the pages."""
    count = {}
    for lines, h in zip(pages_lines, heights):
        seen = set()
        for ln in lines:
            if ln["top"] < h * EDGE or ln["top"] > h * (1 - EDGE):
                seen.add(re.sub(r"\d+", "#", ln["text"]))
        for s in seen:
            count[s] = count.get(s, 0) + 1
    need = max(2, len(pages_lines) // 2)
    return {s for s, n in count.items() if n >= need}


def _header_cells(line):
    cells = []
    for w in line["words"]:
        if cells and w["x0"] - cells[-1]["x1"] <= CELL_GAP:
            cells[-1]["text"] += " " + w["text"]
            cells[-1]["x1"] = w["x1"]
        else:
            cells.append({"text": w["text"], "x0": w["x0"], "x1": w["x1"]})
    return cells


def _is_header(line, following):
    cells = _header_cells(line)
    if len(cells) < MIN_COLS:
        return False
    if any(re.search(r"\d", c["text"]) for c in cells):
        return False                     # a header has words, not numbers
    if not following:
        return False
    starts = [c["x0"] for c in cells]
    hit = {min(range(len(starts)), key=lambda i: abs(starts[i] - w["x0"]))
           for nl in following for w in nl["words"] if min(abs(s - w["x0"]) for s in starts) < 25}
    return len(hit) >= 2


def _column_of(word, starts):
    mid = (word["x0"] + word["x1"]) / 2
    col = 0
    for i, s in enumerate(starts):
        if mid >= s - 4:
            col = i
    return col


def _cells(line, starts):
    out = [""] * len(starts)
    for w in line["words"]:
        c = _column_of(w, starts)
        out[c] = (out[c] + " " + w["text"]).strip()
    return out


def _fits(line, starts):
    """Does the first word of this line begin close to one of the columns?"""
    return min(abs(s - line["words"][0]["x0"]) for s in starts) < 30


def _is_number(text):
    return bool(re.fullmatch(r"[\(\-]?[\d,]+(\.\d+)?\)?", text.strip())) and bool(text.strip())


def stitch_pdf(pdf, max_pages=60):
    """Return (tables, covered_pages). Only tables that run over 2+ pages are returned."""
    pages = pdf.pages[:max_pages]
    all_lines = [_lines(p) for p in pages]
    noise = _margin_noise(all_lines, [float(p.height) for p in pages])

    tables, cur = [], None

    def close():
        nonlocal cur
        if cur and len(cur["data_pages"]) >= 2:
            tables.append(cur)
        cur = None

    for pno, (page, lines) in enumerate(zip(pages, all_lines), 1):
        h = float(page.height)
        body = []
        for k, ln in enumerate(lines):
            key = re.sub(r"\d+", "#", ln["text"])
            in_margin = ln["top"] < h * EDGE or ln["top"] > h * (1 - EDGE)
            if PAGE_NO.match(ln["text"]):
                continue
            if in_margin and key in noise and not _is_header(ln, lines[k + 1:k + 3]):
                continue                       # a running title or footer, but never a column heading
            body.append(ln)

        i = 0
        while i < len(body):
            ln = body[i]
            gap_ok = i == 0 or ln["top"] - body[i - 1]["top"] >= HEADER_GAP
            # inside a table, a line that does not start in the first column is a wrapped
            # row, not a new header
            if gap_ok and cur is not None and cur["anchor"] is not None:
                gap_ok = abs(ln["words"][0]["x0"] - cur["starts"][cur["anchor"]]) < 8
            if gap_ok and _is_header(ln, body[i + 1:i + 3]):
                cells = _header_cells(ln)
                starts = [c["x0"] for c in cells]
                names = [c["text"] for c in cells]
                repeat = cur is not None and cur["names"][0] == names[0] and \
                    len(starts) == len(cur["starts"]) and \
                    all(abs(a - b) < 8 for a, b in zip(starts, cur["starts"]))
                if not repeat:
                    close()
                j = i + 1                      # the header's second line (e.g. "Net / Payable")
                while j < len(body) and body[j]["top"] - body[j - 1]["top"] <= HEADER_WRAP \
                        and not any(re.search(r"\d", w["text"]) for w in body[j]["words"]) \
                        and all(min(abs(s - w["x0"]) for s in starts) < 25 for w in body[j]["words"][:1]):
                    for k, t in enumerate(_cells(body[j], starts)):
                        if t and not repeat:
                            names[k] = (names[k] + " " + t).strip()
                    j += 1
                if repeat:                     # the same heading printed again on a new page
                    i = j
                    continue
                cur = {"starts": starts, "names": names, "rows": [], "data_pages": [],
                       "first_page": pno, "last_page": pno, "merged": 0, "aside": [], "anchor": None}
                i = j
                continue
            if cur is None:
                i += 1
                continue
            if not _fits(ln, cur["starts"]):
                i += 1
                continue                       # stray text (a title, a note): not part of the table
            row = _cells(ln, cur["starts"])
            cur["last_page"] = pno
            if cur["anchor"] is None:
                cur["anchor"] = next((k for k, v in enumerate(row) if v), 0)
                cur["numeric_anchor"] = row[cur["anchor"]].isdigit()
            a = cur["anchor"]
            low = row[a].lower() if row[a] else ""
            if row[a] and low.startswith("total") and sum(1 for v in row if v) <= 2:
                cur["aside"].append({"page": pno, "text": " ".join(v for v in row if v)})
            elif row[a] and cur["numeric_anchor"] and not row[a].isdigit():
                pass                           # a paragraph below the table, not a row
            elif row[a] or not cur["rows"]:
                cur["rows"].append({"cells": row, "pages": {pno}})
                if pno not in cur["data_pages"]:
                    cur["data_pages"].append(pno)
            else:
                prev = cur["rows"][-1]
                clash = any(v and prev["cells"][k] and _is_number(v) and _is_number(prev["cells"][k])
                            for k, v in enumerate(row))
                if clash or not any(row):
                    cur["aside"].append({"page": pno, "text": " ".join(v for v in row if v)})
                else:
                    for k, v in enumerate(row):
                        if v:
                            prev["cells"][k] = (prev["cells"][k] + " " + v).strip()
                    prev["pages"].add(pno)
                    cur["merged"] += 1
            i += 1
    close()
    covered = set()
    for t in tables:
        covered |= set(t["data_pages"])
    return tables, covered


def to_entry(t):
    rows = [t["names"]] + [r["cells"] for r in t["rows"]]
    cross = sum(1 for r in t["rows"] if len(r["pages"]) > 1)
    notes = []
    if cross:
        notes.append(f"{cross} row(s) that were cut by a page break were joined back together.")
    empty = [rows[0][k] for k in range(len(rows[0])) if not any(r[k] for r in rows[1:])]
    if empty:
        notes.append("Column(s) " + ", ".join(f"“{n}”" for n in empty) +
                     " have no values. The PDF may have printed the values under a neighbouring heading, so check the headings.")
    if t["aside"]:
        notes.append("Left out of the table: " + "; ".join(
            f"“{a['text']}” (page {a['page']})" for a in t["aside"][:6]) + ".")
    first, last = t["data_pages"][0], t["data_pages"][-1]
    return {"method": "pdf_stitched", "rows": rows, "n_rows": len(rows), "n_cols": len(t["names"]),
            "where": f"Pages {first} to {last}", "notes": notes, "set_aside": t["aside"]}