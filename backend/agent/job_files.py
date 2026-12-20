import re
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.views import APIView

JOB = re.compile(r"^run_\d{8}_\d{6}_[0-9a-f]{6}$")
HIDDEN = {"code.py", "result.json", "_codes.json"}


class JobFileView(APIView):
    def get(self, request, job, name):
        if not JOB.match(job) or name in HIDDEN or name.startswith("df_") or name != Path(name).name:
            raise Http404
        path = settings.JOBS_DIR / job / name
        if not path.is_file():
            raise Http404
        return FileResponse(open(path, "rb"), as_attachment=True, filename=name)