from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from io import BytesIO

import pandas as pd

from pipeline.exports import EXPORT_TYPES, to_bytes
from pipeline.models import Dataset
from .models import AgentSettings, Chat, Message, Step
from .runner import start_turn
from .serializers import ChatDetailSerializer, ChatListSerializer

import re

from django.http import FileResponse, Http404

from .charts import chart_dir

DECISIONS = {"allow", "deny", "allow_chat", "allow_all"}


def bad(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message}, status=code)


def detail(chat, code=status.HTTP_200_OK):
    chat = Chat.objects.prefetch_related("datasets__versions", "messages", "steps").get(pk=chat.pk)
    return Response(ChatDetailSerializer(chat).data, status=code)


def set_datasets(chat, ids):
    chat.datasets.set(Dataset.objects.filter(pk__in=ids or [], status=Dataset.Status.PROCESSED))


class ChatListView(APIView):
    def get(self, request):
        return Response(ChatListSerializer(Chat.objects.all(), many=True).data)

    def post(self, request):
        chat = Chat.objects.create()
        set_datasets(chat, request.data.get("dataset_ids"))
        return detail(chat, status.HTTP_201_CREATED)


class ChatDetailView(APIView):
    def get(self, request, pk):
        return detail(get_object_or_404(Chat, pk=pk))

    def patch(self, request, pk):
        chat = get_object_or_404(Chat, pk=pk)
        if "title" in request.data:
            chat.title = str(request.data["title"]).strip()[:200] or "New chat"
        if request.data.get("allow_mode") in Chat.AllowMode.values:
            chat.allow_mode = request.data["allow_mode"]
        if "dataset_ids" in request.data:
            set_datasets(chat, request.data["dataset_ids"])
        chat.save()
        return detail(chat)

    def delete(self, request, pk):
        get_object_or_404(Chat, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MessageCreateView(APIView):
    def post(self, request, pk):
        chat = get_object_or_404(Chat, pk=pk)
        content = str(request.data.get("content", "")).strip()
        if not content:
            return bad("Write a message first.")
        if chat.state != Chat.State.IDLE:
            return bad("TaiVision is still working on your last message.", status.HTTP_409_CONFLICT)

        Message.objects.create(chat=chat, role=Message.Role.USER, content=content)
        if chat.title == "New chat":
            chat.title = content[:60] + ("…" if len(content) > 60 else "")
        chat.state = Chat.State.RUNNING
        chat.save()
        start_turn(chat.pk)
        return detail(chat, status.HTTP_202_ACCEPTED)


class StepDecisionView(APIView):
    def post(self, request, pk, step_id):
        chat = get_object_or_404(Chat, pk=pk)
        step = get_object_or_404(Step, pk=step_id, chat=chat)
        decision = request.data.get("decision")
        if decision not in DECISIONS:
            return bad("Choose allow, deny, allow for this chat, or allow all.")
        if step.status != Step.Status.PENDING:
            return bad("This step has already been decided.", status.HTTP_409_CONFLICT)

        step.decision = decision
        step.user_reply = str(request.data.get("reply", "")).strip()
        excluded = request.data.get("excluded") or []
        if isinstance(excluded, list):
            step.detail = {**step.detail, "excluded": [int(i) for i in excluded if str(i).isdigit()]}
        step.status = Step.Status.DENIED if decision == "deny" else Step.Status.APPROVED
        step.save()
        if decision == "allow_chat":
            chat.allow_mode = Chat.AllowMode.CHAT
        if decision == "allow_all":
            settings_row = AgentSettings.get()
            settings_row.allow_all = True
            settings_row.save()
        chat.state = Chat.State.RUNNING
        chat.save()
        start_turn(chat.pk)
        return detail(chat, status.HTTP_202_ACCEPTED)


class AgentSettingsView(APIView):
    def get(self, request):
        return Response({"allow_all": AgentSettings.get().allow_all})

    def patch(self, request):
        row = AgentSettings.get()
        if "allow_all" in request.data:
            row.allow_all = bool(request.data["allow_all"])
            row.save()
        return Response({"allow_all": row.allow_all})



class ChartImageView(APIView):
    def get(self, request, name):
        if not re.fullmatch(r"[0-9a-f]{32}\.png", name):
            raise Http404
        path = chart_dir() / name
        if not path.exists():
            raise Http404
        return FileResponse(open(path, "rb"), content_type="image/png")



class MessageExportView(APIView):
    def get(self, request, pk, fmt):
        msg = get_object_or_404(Message, pk=pk)
        d = msg.data or {}
        if fmt not in EXPORT_TYPES or d.get("kind") not in ("table", "chart"):
            raise Http404
        out = to_bytes(pd.DataFrame(d["rows"], columns=d["columns"]), fmt)
        name = re.sub(r"[^\w\- ]", "", d.get("title") or "table").strip() or "table"
        return FileResponse(BytesIO(out), as_attachment=True, filename=f"{name}.{fmt}",
                            content_type=EXPORT_TYPES[fmt])