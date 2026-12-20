import re
from io import BytesIO

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from agent.models import Message
from .builders import BUILDERS
from .models import Report, ReportItem
from .numbers import check_report
from .serializers import ReportListSerializer, ReportSerializer


def detail(report, code=status.HTTP_200_OK):
    report = Report.objects.prefetch_related("items").get(pk=report.pk)
    return Response(ReportSerializer(report).data, status=code)


def snapshot(message):
    """Freeze a chat result into a report item, so later chat changes don't alter the report."""
    kind = message.data.get("kind")
    if kind in ("chart", "table", "kpis"):
        return kind, message.data.get("title", ""), message.data, message.content
    return "text", "Findings", {}, message.content


class ReportListView(APIView):
    def get(self, request):
        return Response(ReportListSerializer(Report.objects.all(), many=True).data)

    def post(self, request):
        title = str(request.data.get("title", "")).strip()[:200] or "Untitled report"
        return detail(Report.objects.create(title=title), status.HTTP_201_CREATED)


class ReportDetailView(APIView):
    def get(self, request, pk):
        return detail(get_object_or_404(Report, pk=pk))

    def patch(self, request, pk):
        report = get_object_or_404(Report, pk=pk)
        if "title" in request.data:
            report.title = str(request.data["title"]).strip()[:200] or "Untitled report"
        report.save()
        return detail(report)

    def delete(self, request, pk):
        get_object_or_404(Report, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReportItemCreateView(APIView):
    def post(self, request, pk):
        report = get_object_or_404(Report, pk=pk)
        if request.data.get("message_id"):
            kind, title, data, text = snapshot(get_object_or_404(Message, pk=request.data["message_id"]))
        elif request.data.get("kind") == "text":
            kind, title, data, text = "text", str(request.data.get("title", "New section")), {}, str(request.data.get("text", ""))
        else:
            return Response({"error": "Send a message_id, or kind 'text'."}, status=status.HTTP_400_BAD_REQUEST)
        last = report.items.order_by("-position").first()
        ReportItem.objects.create(report=report, kind=kind, title=title[:300], data=data, text=text,
                                  position=(last.position + 1) if last else 0)
        report.save()
        return detail(report, status.HTTP_201_CREATED)


class ReportItemDetailView(APIView):
    def patch(self, request, pk, item_id):
        item = get_object_or_404(ReportItem, pk=item_id, report_id=pk)
        for field in ("title", "text"):
            if field in request.data:
                setattr(item, field, str(request.data[field]))
        item.save()
        item.report.save()
        if "text" in request.data:
            check_report(item.report)
        return detail(item.report)

    def delete(self, request, pk, item_id):
        item = get_object_or_404(ReportItem, pk=item_id, report_id=pk)
        report = item.report
        item.delete()
        report.save()
        return detail(report)


class ReportReorderView(APIView):
    def post(self, request, pk):
        report = get_object_or_404(Report, pk=pk)
        for i, item_id in enumerate(request.data.get("ids", [])):
            ReportItem.objects.filter(report=report, pk=item_id).update(position=i)
        report.save()
        return detail(report)


class ReportExportView(APIView):
    def get(self, request, pk, fmt):
        report = get_object_or_404(Report, pk=pk)
        if fmt not in BUILDERS:
            raise Http404
        builder, content_type = BUILDERS[fmt]
        name = (re.sub(r"[^\w\- ]", "", report.title).strip() or "report") + f".{fmt}"
        return FileResponse(BytesIO(builder(report)), as_attachment=True, filename=name, content_type=content_type)