import re
import threading

from django.db import connection

from .llm import LLMError, LLMNotConnected, complete
from .models import AgentSettings, Chat, Message, Step
from .prompt import build_system
from .privacy import current_step, mask_for_ai
from .tools import REGISTRY, TOOL_SCHEMAS, ToolError, _refs, describe_data

MAX_ROUNDS = 15
SUGGESTIONS = re.compile(r"```suggestions\s*\n(.*?)```", re.DOTALL)


# ---------- background thread ----------

def start_turn(chat_id):
    threading.Thread(target=_run_safely, args=(chat_id,), daemon=True).start()


def _run_safely(chat_id):
    try:
        _run(chat_id)
    finally:
        connection.close()


def _run(chat_id):
    chat = Chat.objects.get(pk=chat_id)
    final_state = Chat.State.IDLE
    try:
        final_state = agent_turn(chat)
    except LLMNotConnected as e:
        Message.objects.create(chat=chat, role=Message.Role.ASSISTANT, content=str(e), data={"kind": "notice"})
    except LLMError as e:
        Message.objects.create(chat=chat, role=Message.Role.ASSISTANT, content=str(e), data={"kind": "error"})
    except Exception as e:
        Message.objects.create(chat=chat, role=Message.Role.ASSISTANT,
                               content=f"Something went wrong inside TaiVision: {e}", data={"kind": "error"})
    finally:
        if final_state == Chat.State.IDLE:
            chat.steps.filter(status=Step.Status.RUNNING).update(status=Step.Status.FAILED)
        Chat.objects.filter(pk=chat_id).update(state=final_state)


# ---------- transcript helpers ----------

def split_suggestions(text):
    text = text or ""
    m = SUGGESTIONS.search(text)
    if not m:
        return text.strip(), []
    items = [line.strip().lstrip("-•* ").strip() for line in m.group(1).splitlines()]
    return (text[:m.start()] + text[m.end():]).strip(), [i for i in items if i][:4]


def outstanding_calls(chat):
    last = chat.transcript[-1] if chat.transcript else None
    if not last or last["role"] != "assistant" or not isinstance(last["content"], list):
        return []
    return [b for b in last["content"] if b.get("type") == "tool_use"]


def append_user_content(chat, blocks):
    """Add blocks to the transcript as a user turn, merging with a user turn already there."""
    t = chat.transcript
    if t and t[-1]["role"] == "user":
        if isinstance(t[-1]["content"], str):
            t[-1]["content"] = [{"type": "text", "text": t[-1]["content"]}]
        t[-1]["content"].extend(blocks)
    else:
        t.append({"role": "user", "content": blocks})


def sync_user_messages(chat):
    new = list(chat.messages.filter(role=Message.Role.USER, id__gt=chat.processed_until).order_by("id"))
    if not new:
        return
    calls = outstanding_calls(chat)
    if calls:   # only after an error: close the old steps so the transcript stays valid
        blocks = []
        for call in calls:
            step = chat.steps.filter(tool_call_id=call["id"]).first()
            if step and step.status in (Step.Status.DONE, Step.Status.FAILED):
                blocks.append({"type": "tool_result", "tool_use_id": call["id"], "content": step.detail.get("ai_result", "")})
            else:
                if step:
                    step.status = Step.Status.DENIED
                    step.save()
                blocks.append({"type": "tool_result", "tool_use_id": call["id"], "is_error": True,
                               "content": "Not run: the user sent a new message instead."})
        append_user_content(chat, blocks)
    append_user_content(chat, [{"type": "text", "text": m.content} for m in new])
    chat.processed_until = new[-1].id
    chat.save(update_fields=["transcript", "processed_until"])


# ---------- steps ----------

def permission_given(chat):
    chat.refresh_from_db(fields=["allow_mode"])
    return chat.allow_mode == Chat.AllowMode.CHAT or AgentSettings.get().allow_all

def create_step(chat, call):
    inp = call.get("input") or {}
    entry = REGISTRY.get(call["name"])
    needs = bool(entry and entry[1]) and not permission_given(chat)
    detail = {"input": inp, "why": inp.get("why", ""), "code": inp.get("code", ""),
              "affects": inp.get("affects", "")}
    try:
        detail["data_used"] = describe_data(inp)
    except Exception:
        detail["data_used"] = ""
    if entry and entry[2]:
        try:
            detail["plan"] = entry[2](inp)      # e.g. the cleaning plan, with what each step will change
        except Exception as e:
            detail["plan_error"] = str(e)
    return Step.objects.create(
        chat=chat,
        kind=inp.get("purpose") or call["name"],
        title=(inp.get("title") or call["name"].replace("_", " ").capitalize())[:300],
        status=Step.Status.PENDING if needs else Step.Status.APPROVED,
        tool_call_id=call["id"],
        detail=detail,
    )

def execute_step(step, call):
    step.status = Step.Status.RUNNING
    step.save(update_fields=["status", "updated_at"])
    entry = REGISTRY.get(call["name"])
    try:
        if not entry:
            raise ToolError(f"Unknown tool '{call['name']}'.")
        current_step.set(step)
        ai_result, ui_result = entry[0](call.get("input") or {}, step)
        step.status = Step.Status.DONE
    except ToolError as e:
        ai_result = ui_result = str(e)
        step.status = Step.Status.FAILED
    except Exception as e:
        ai_result = ui_result = f"TaiVision error while running this step: {e}"
        step.status = Step.Status.FAILED
    try:   # the AI gets codes instead of real personal values; you keep the real ones
        ai_result = mask_for_ai(ai_result, _refs(call.get("input") or {}))
    except Exception:
        ai_result = "(Output withheld: TaiVision could not check it for personal data.)"
    step.detail = {**step.detail, "ai_result": ai_result, "result": ui_result[:4000]}
    step.save()


def collect_results(chat):
    """Run what is approved. Returns tool_result blocks, or None while any step waits for the user."""
    calls = outstanding_calls(chat)
    steps = {s.tool_call_id: s for s in chat.steps.filter(tool_call_id__in=[c["id"] for c in calls])}

    for call in calls:   # first: is anything still waiting?
        step = steps.get(call["id"]) or create_step(chat, call)
        steps[call["id"]] = step
        if step.status == Step.Status.PENDING:
            if permission_given(chat):
                step.status = Step.Status.APPROVED
                step.save()
            else:
                return None

    blocks = []
    for call in calls:
        step = steps[call["id"]]
        if step.status == Step.Status.APPROVED:
            execute_step(step, call)
        reply = f"\n\nThe user added: {step.user_reply}" if step.user_reply else ""
        if step.status == Step.Status.DENIED:
            blocks.append({"type": "tool_result", "tool_use_id": call["id"], "is_error": True,
                           "content": f"The user did not allow this step.{reply}"})
        else:
            block = {"type": "tool_result", "tool_use_id": call["id"],
                     "content": step.detail.get("ai_result", "") + reply}
            if step.status == Step.Status.FAILED:
                block["is_error"] = True
            blocks.append(block)
    return blocks


# ---------- the loop ----------

def agent_turn(chat):
    """Runs until the AI gives a final answer, a step needs permission, or the round limit."""
    sync_user_messages(chat)
    for _ in range(MAX_ROUNDS):
        if outstanding_calls(chat):
            blocks = collect_results(chat)
            if blocks is None:
                return Chat.State.WAITING
            append_user_content(chat, blocks)
            chat.save(update_fields=["transcript"])

        reply = complete(build_system(chat), chat.transcript, TOOL_SCHEMAS)
        content = reply["content"] or [{"type": "text", "text": "(no reply)"}]
        chat.transcript.append({"role": "assistant", "content": content})
        chat.save(update_fields=["transcript"])

        final = not reply["tool_calls"]
        text, suggestions = split_suggestions(reply["text"])
        if text:
            data = {"suggestions": suggestions} if final and suggestions else {}
            Message.objects.create(chat=chat, role=Message.Role.ASSISTANT, content=text, data=data)
        if final:
            return Chat.State.IDLE
        for call in reply["tool_calls"]:
            create_step(chat, call)

    Message.objects.create(
        chat=chat, role=Message.Role.ASSISTANT, data={"kind": "notice"},
        content=f"I stopped after {MAX_ROUNDS} rounds so I don’t run on and on. Tell me how you’d like me to continue.")
    return Chat.State.IDLE