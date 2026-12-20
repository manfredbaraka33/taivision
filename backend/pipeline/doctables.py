from io import BytesIO

from .pasting import MAX_ROWS, MAX_TABLES, _clean, _fits, _numeric_enough, _pad, _trim
from .pdfstitch import stitch_pdf, to_entry

MAX_PAGES = 40


def _finish(raw_rows):
    rows = _trim(_pad([[_clean("" if c is None else c) for c in r] for r in raw_rows]))
    return rows if len(rows) >= 2 and len(rows[0]) >= 2 else None


def _entry(method, rows, where):
    return {"method": method, "rows": rows, "n_rows": len(rows), "n_cols": len(rows[0]), "where": where}


def pdf_tables(data):
    """Find tables in a PDF that has real text. Returns (tables, note)."""
    import pdfplumber

    found, text_chars, total_pages, stitch_notes = [], 0, 0, []
    with pdfplumber.open(BytesIO(data)) as pdf:
        total_pages = len(pdf.pages)
        stitched, covered = stitch_pdf(pdf, MAX_PAGES)
        for t in stitched:
            entry = to_entry(t)
            if entry["n_rows"] <= MAX_ROWS:
                found.append(entry)
                stitch_notes += entry["notes"]
        for number, page in enumerate(pdf.pages[:MAX_PAGES], 1):
            text_chars += len((page.extract_text() or "").strip())
            if number in covered:
                continue    # already part of a table joined across pages
            ruled = page.extract_tables()
            candidates = [("pdf_lines", t) for t in ruled]
            if not ruled:   # no drawn lines: fall back to text alignment
                candidates = [("pdf_text", t) for t in page.extract_tables(
                    table_settings={"vertical_strategy": "text", "horizontal_strategy": "text"})]
            for method, raw in candidates:
                rows = _finish(raw)
                if not rows or len(rows) > MAX_ROWS:
                    continue
                if method == "pdf_text" and not (_fits(rows, 3) and _numeric_enough(rows)):
                    continue    # prose, not a table
                found.append(_entry(method, rows, f"Page {number}"))
            if len(found) >= MAX_TABLES:
                found = found[:MAX_TABLES]
                break

    note = None
    if text_chars == 0:
        note = "This PDF has no selectable text, so it is probably a scan or a photo. TaiVision can’t read scans yet."
    elif total_pages > MAX_PAGES:
        note = f"Only the first {MAX_PAGES} of {total_pages} pages were read."

    if stitch_notes:
        note = " ".join(([note] if note else []) + stitch_notes)
    return found, note


def docx_tables(data):
    """Find tables in a Word (.docx) file. Returns (tables, note)."""
    from docx import Document

    found = []
    for n, table in enumerate(Document(BytesIO(data)).tables, 1):
        raw = []
        for row in table.rows:
            cells, last = [], None
            for c in row.cells:
                cells.append("" if c._tc is last else c.text)   # a merged cell is written once
                last = c._tc
            raw.append(cells)
        rows = _finish(raw)
        if rows and len(rows) <= MAX_ROWS:
            found.append(_entry("word", rows, f"Table {n} in the document"))
        if len(found) >= MAX_TABLES:
            break
    return found, None