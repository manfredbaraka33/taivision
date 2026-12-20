from pathlib import Path

from django.conf import settings
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .doctables import docx_tables, pdf_tables
from .paste_views import bad


class DocumentTablesView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return bad("No file received.")
        if upload.size == 0:
            return bad("The file is empty.")
        if upload.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return bad(f"The file is larger than {settings.MAX_UPLOAD_MB} MB.")

        ext = Path(upload.name).suffix.lower().lstrip(".")
        data = upload.read()
        try:
            if ext == "pdf":
                if not data.startswith(b"%PDF"):
                    return bad("The file is named .pdf but is not a real PDF.")
                tables, note = pdf_tables(data)
            elif ext == "docx":
                if not data.startswith(b"PK\x03\x04"):
                    return bad("The file is named .docx but is not a real Word file.")
                tables, note = docx_tables(data)
            elif ext == "doc":
                return bad("Old .doc files aren’t supported. Open it in Word and save it as .docx.")
            else:
                return bad("Choose a PDF or a Word (.docx) file.")
        except Exception as e:
            return bad(f"Could not read this file: {e}")
        return Response({"tables": tables, "note": note})