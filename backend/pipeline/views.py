import hashlib
import re
from io import BytesIO
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalogue import catalogue_entry, default_title, refresh_catalogue
from .exports import EXPORT_TYPES, to_bytes
from .loaders import load_raw, make_columns
from .models import Dataset, DatasetVersion
from .sandbox import run_code
from .serializers import DatasetSerializer, DatasetSummarySerializer
from .storage import delete_dataset_files, save_version

ALLOWED_TYPES = {"csv", "xls", "xlsx"}
SIGNATURES = {"xlsx": b"PK\x03\x04", "xls": b"\xd0\xcf\x11\xe0"}
PREVIEW_HEAD, PREVIEW_TAIL = 30, 10


def bad(message):
    return Response({"error": message}, status=status.HTTP_400_BAD_REQUEST)


def detect_type(upload):
    ext = Path(upload.name).suffix.lower().lstrip(".")
    if ext not in ALLOWED_TYPES:
        return None, f"Unsupported file type '.{ext}'. Upload CSV, XLS or XLSX."
    head = upload.read(2048)
    upload.seek(0)
    if ext in SIGNATURES and not head.startswith(SIGNATURES[ext]):
        return None, f"The file is named .{ext} but its content is not a real {ext.upper()} file."
    if ext == "csv" and b"\x00" in head:
        return None, "The file is named .csv but contains binary data."
    return ext, None


def file_sha256(upload):
    h = hashlib.sha256()
    for chunk in upload.chunks():
        h.update(chunk)
    upload.seek(0)
    return h.hexdigest()


def rows_payload(df, start, stop):
    return [{"index": i, "cells": df.iloc[i].tolist()} for i in range(start, stop)]


class UploadView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return bad("No file received. Send it in a field named 'file'.")
        if upload.size == 0:
            return bad("The file is empty.")
        if upload.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return bad(f"File is {upload.size / 1_048_576:.1f} MB; the limit is {settings.MAX_UPLOAD_MB} MB.")

        file_type, error = detect_type(upload)
        if error:
            return bad(error)

        file_hash = file_sha256(upload)
        existing = Dataset.objects.filter(file_hash=file_hash).first()
        if existing:
            return Response({"duplicate": True, "dataset": DatasetSerializer(existing).data})

        dataset = Dataset.objects.create(
            original_name=upload.name, file=upload, file_type=file_type, file_hash=file_hash)
        return Response({"duplicate": False, "dataset": DatasetSerializer(dataset).data},
                        status=status.HTTP_201_CREATED)


class PreviewView(APIView):
    def get(self, request, pk):
        dataset = get_object_or_404(Dataset, pk=pk)
        try:
            raw = load_raw(dataset)
        except Exception as e:
            return bad(f"Could not read the file: {e}")
        n = len(raw)
        head_stop = min(PREVIEW_HEAD, n)
        tail_start = max(head_stop, n - PREVIEW_TAIL)
        return Response({
            "dataset": DatasetSerializer(dataset).data,
            "total_rows": n,
            "column_count": raw.shape[1],
            "head": rows_payload(raw, 0, head_stop),
            "tail": rows_payload(raw, tail_start, n),
        })


class ConfirmView(APIView):
    def post(self, request, pk):
        dataset = get_object_or_404(Dataset, pk=pk)
        try:
            header_row = int(request.data.get("header_row"))
            last_row = int(request.data.get("last_row"))
            pii_idx = [int(i) for i in request.data.get("pii_columns", [])]
        except (TypeError, ValueError):
            return bad("Header row, last row and PII columns must be numbers.")

        raw = load_raw(dataset)
        n, width = raw.shape
        if not (0 <= header_row < last_row < n):
            return bad("The last row must come after the header row.")
        if any(i < 0 or i >= width for i in pii_idx):
            return bad("A PII column is outside the table.")

        columns = make_columns(raw.iloc[header_row].tolist())
        df = raw.iloc[header_row + 1:last_row + 1].copy()
        df.columns = columns
        df = df.reset_index(drop=True)
        pii_names = [columns[i] for i in pii_idx]

        save_version(dataset, DatasetVersion.Kind.ORIGINAL, df, pii_names)
        dataset.header_row = header_row
        dataset.last_row = last_row
        dataset.pii_columns = pii_names
        dataset.status = Dataset.Status.PROCESSED
        refresh_catalogue(dataset)
        dataset.save()
        return Response({"dataset": DatasetSerializer(dataset).data, "columns": columns})


class DatasetListView(APIView):
    def get(self, request):
        datasets = Dataset.objects.filter(status=Dataset.Status.PROCESSED)
        return Response(DatasetSummarySerializer(datasets, many=True).data)


class LibraryView(APIView):
    def get(self, request):
        datasets = Dataset.objects.filter(status=Dataset.Status.PROCESSED).prefetch_related("versions")
        return Response([catalogue_entry(d) for d in datasets])


class DatasetDetailView(APIView):
    def get(self, request, pk):
        return Response(DatasetSerializer(get_object_or_404(Dataset, pk=pk)).data)

    def patch(self, request, pk):
        dataset = get_object_or_404(Dataset, pk=pk)
        for field in ("title", "description"):
            if field in request.data:
                setattr(dataset, field, str(request.data[field]).strip())
        if not dataset.title:
            dataset.title = default_title(dataset)
        dataset.save()
        return Response(DatasetSerializer(dataset).data)

    def delete(self, request, pk):
        dataset = get_object_or_404(Dataset, pk=pk)
        delete_dataset_files(dataset)
        dataset.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SandboxRunView(APIView):
    def post(self, request):
        code = request.data.get("code", "")
        if not str(code).strip():
            return bad("There is no code to run.")
        dataset = get_object_or_404(Dataset, pk=request.data.get("dataset_id"),
                                    status=Dataset.Status.PROCESSED)
        version = dataset.version(request.data.get("version", "original"))
        if not version or not Path(version.masked_parquet_path).exists():
            return bad("That version of the dataset has no masked copy. Confirm the file again.")
        return Response(run_code(code, {"df": version.masked_parquet_path}))



class DatasetExportView(APIView):
    def get(self, request, pk, version, fmt):
        dataset = get_object_or_404(Dataset, pk=pk, status=Dataset.Status.PROCESSED)
        if fmt not in EXPORT_TYPES:
            raise Http404
        v = dataset.version(version)
        if not v:
            raise Http404
        masked = request.query_params.get("masked") == "1"
        path = Path(v.masked_parquet_path if masked else v.parquet_path)
        if not path.exists():
            return bad("The saved file for this version is missing. Upload and confirm the file again.")
        try:
            data = to_bytes(pd.read_parquet(path), fmt, typed=(version != "original"),
                            skip=set(dataset.pii_columns))
        except ValueError as e:
            return bad(str(e))
        label = {"original": "original", "clean": "cleaned", "set_aside": "set-aside rows"}.get(version, version)
        name = re.sub(r"[^\w\- ]", "", f"{dataset.title} - {label}").strip() or "data"
        return FileResponse(BytesIO(data), as_attachment=True, filename=f"{name}.{fmt}",
                            content_type=EXPORT_TYPES[fmt])