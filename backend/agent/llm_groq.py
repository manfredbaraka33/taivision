import json
import time
from collections import deque

from django.conf import settings

from .llm import LLMError, LLMNotConnected

TOKEN_BUDGET = 6500      # Groq's free tier allows about 7,000 input tokens per minute
OLD_RESULT_CHARS = 600   # older tool results are shortened to this
TOOL_DESC_CHARS = 350    # tool descriptions are shortened to this
_sent = deque()          # (time, estimated tokens) of recent requests


def _estimate(payload):
    return int(len(json.dumps(payload, ensure_ascii=False)) / 3.2)


def _wait_for_room(est):
    """Pause until this request fits inside the per-minute token budget."""
    while True:
        now = time.monotonic()
        while _sent and now - _sent[0][0] > 60:
            _sent.popleft()
        used = sum(t for _, t in _sent)
        if not _sent or used + est <= TOKEN_BUDGET:
            return
        time.sleep(min(60 - (now - _sent[0][0]) + 1, 15))


def _short(text, limit):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    i = cut.rfind(". ")
    return cut[:i + 1] if i > limit // 2 else cut


def _strip_descriptions(schema):
    if isinstance(schema, dict):
        return {k: _strip_descriptions(v) for k, v in schema.items() if k != "description"}
    if isinstance(schema, list):
        return [_strip_descriptions(v) for v in schema]
    return schema


def _to_openai_tools(tools):
    return [{"type": "function",
             "function": {"name": t["name"],
                          "description": _short(t["description"], TOOL_DESC_CHARS),
                          "parameters": _strip_descriptions(t["input_schema"])}}
            for t in tools]


def _to_openai_messages(system, messages):
    """Claude block format -> OpenAI chat format, with older tool results shortened."""
    last_results = -1
    for i, m in enumerate(messages):
        if m["role"] == "user" and isinstance(m["content"], list) \
                and any(b["type"] == "tool_result" for b in m["content"]):
            last_results = i

    out = [{"role": "system", "content": system}]
    for i, m in enumerate(messages):
        content = m["content"]
        if isinstance(content, str):
            out.append({"role": m["role"], "content": content})
            continue

        if m["role"] == "assistant":
            text = "".join(b["text"] for b in content if b["type"] == "text")
            calls = [{"id": b["id"], "type": "function",
                      "function": {"name": b["name"], "arguments": json.dumps(b["input"], ensure_ascii=False)}}
                     for b in content if b["type"] == "tool_use"]
            msg = {"role": "assistant", "content": text or None}
            if calls:
                msg["tool_calls"] = calls
            out.append(msg)
        else:
            for b in content:
                if b["type"] == "tool_result":
                    body = b["content"] if isinstance(b["content"], str) else json.dumps(b["content"])
                    if i != last_results and len(body) > OLD_RESULT_CHARS:
                        body = body[:OLD_RESULT_CHARS] + " … (shortened)"
                    if b.get("is_error"):
                        body = "ERROR: " + body
                    out.append({"role": "tool", "tool_call_id": b["tool_use_id"], "content": body})
            text = "\n\n".join(b["text"] for b in content if b["type"] == "text")
            if text:
                out.append({"role": "user", "content": text})
    return out


def complete_groq(system, messages, tools, max_tokens):
    if not settings.GROQ_API_KEY:
        raise LLMNotConnected("LLM_PROVIDER is groq, but GROQ_API_KEY is empty in secrets.env.")
    import groq

    client = groq.Groq(api_key=settings.GROQ_API_KEY, max_retries=0)   # we handle retries below
    kwargs = {"model": settings.GROQ_MODEL, "max_tokens": max_tokens,
              "messages": _to_openai_messages(system, messages)}
    if tools:
        kwargs["tools"] = _to_openai_tools(tools)

    est = _estimate(kwargs)
    _wait_for_room(est)
    _sent.append((time.monotonic(), est))

    started = time.monotonic()
    resp = None
    for attempt in range(4):
        try:
            resp = client.chat.completions.create(**kwargs)
            break
        except groq.RateLimitError as e:
            if attempt == 3:
                raise LLMError("Groq’s free-tier limit is reached. Wait a few minutes and send your message again, "
                               f"or check Limits in the Groq Console. Groq said: {e}") from e
            try:
                wait = float(e.response.headers.get("retry-after", 0))
            except (AttributeError, TypeError, ValueError):
                wait = 0
            time.sleep(min(max(wait, 5 * (attempt + 1)), 60))
        except groq.BadRequestError as e:
            raise LLMError(
                "Groq rejected the request. The model may have written a broken tool call. "
                f"Send your message again. Groq said: {e}") from e
        except groq.APIConnectionError as e:
            raise LLMError("Can’t reach Groq. Check your internet connection.") from e
        except groq.APIStatusError as e:
            if e.status_code == 413:
                raise LLMError(
                    f"This request (about {est:,} tokens) is bigger than Groq’s free tier allows in one minute. "
                    "The biggest parts are the library catalogue and the conversation so far. "
                    "Start a new chat, or delete datasets you don’t need from the Library, and try again.") from e
            raise LLMError(f"Groq API error: {e}") from e
        except groq.APIError as e:
            raise LLMError(f"Groq API error: {e}") from e

    choice = resp.choices[0]
    msg = choice.message
    content = []
    if msg.content:
        content.append({"type": "text", "text": msg.content})
    for call in msg.tool_calls or []:
        try:
            args = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError:
            raise LLMError("The model wrote a tool call that isn’t valid. Send your message again.")
        content.append({"type": "tool_use", "id": call.id, "name": call.function.name, "input": args})

    return {
        "content": content,
        "text": "".join(b["text"] for b in content if b["type"] == "text"),
        "tool_calls": [b for b in content if b["type"] == "tool_use"],
        "stop_reason": choice.finish_reason,
        "model": settings.GROQ_MODEL,
        "latency_s": round(time.monotonic() - started, 2),
        "estimated_input_tokens": est,
        "usage": {"input_tokens": resp.usage.prompt_tokens, "output_tokens": resp.usage.completion_tokens},
    }