import csv
import hashlib
import io
from datetime import datetime

from django.conf import settings
from django.core.files.base import ContentFile
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Dataset
from .pasting import MAX_COLS, MAX_ROWS, find_tables
from .serializers import DatasetSerializer

MAX_TEXT = 2_000_000
MAX_HTML = 8_000_000


def bad(message):
    return Response({"error": message}, status=status.HTTP_400_BAD_REQUEST)


def _cell(value):
    return " ".join(str(value if value is not None else "").split())


class PasteDetectView(APIView):
    def post(self, request):
        text = str(request.data.get("text") or "")
        html = str(request.data.get("html") or "")
        if not text.strip() and not html.strip():
            return bad("Paste some data first.")
        if len(text) > MAX_TEXT:
            return bad("This paste is too large. Pasting is meant for small tables such as weekly totals. "
                       "Save big data as a CSV or Excel file and upload it instead.")
        if len(html) > MAX_HTML:
            html = ""     # too big to read; fall back to the plain text
        return Response({"tables": find_tables(text, html)})


class PasteSaveView(APIView):
    def post(self, request):
        rows = request.data.get("rows")
        if not isinstance(rows, list) or len(rows) < 2 or not all(isinstance(r, list) for r in rows):
            return bad("Choose a table with at least two rows.")
        if len(rows) > MAX_ROWS:
            return bad(f"This table has {len(rows):,} rows. Pasting is limited to {MAX_ROWS:,}. Upload it as a file instead.")
        width = max(len(r) for r in rows)
        if width < 1 or width > MAX_COLS:
            return bad("The table has no columns, or too many.")

        clean = [[_cell(c) for c in r] + [""] * (width - len(r)) for r in rows]
        buf = io.StringIO()
        csv.writer(buf, delimiter="\t", lineterminator="\n").writerows(clean)
        data = buf.getvalue().encode("utf-8")
        if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return bad("This paste is too large. Upload it as a file instead.")

        file_hash = hashlib.sha256(data).hexdigest()
        existing = Dataset.objects.filter(file_hash=file_hash).first()
        if existing:
            return Response({"duplicate": True, "dataset": DatasetSerializer(existing).data})

        title = str(request.data.get("title") or "").strip()[:200] or f"Pasted data {datetime.now():%Y-%m-%d %H:%M}"
        dataset = Dataset.objects.create(
            original_name=f"{title} (pasted)"[:255], title=title,
            description=str(request.data.get("description") or "").strip(),
            file=ContentFile(data, name=f"pasted_{file_hash[:10]}.tsv"),
            file_type="paste", file_hash=file_hash)
        return Response({"duplicate": False, "dataset": DatasetSerializer(dataset).data},
                        status=status.HTTP_201_CREATED)