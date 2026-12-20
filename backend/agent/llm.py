from django.conf import settings


class LLMNotConnected(Exception):
    pass


class LLMError(Exception):
    pass


def complete(system, messages, tools=None, max_tokens=4096):
    """Send the conversation to the AI. Returns a provider-independent result."""
    provider = settings.LLM_PROVIDER
    if provider == "none":
        raise LLMNotConnected(
            "The AI isn’t connected yet. When you have API credits, add your key to "
            "ANTHROPIC_API_KEY in secrets.env and set LLM_PROVIDER=anthropic.")
    if provider == "anthropic":
        return _anthropic(system, messages, tools, max_tokens)
    if provider == "groq":
        from .llm_groq import complete_groq
        return complete_groq(system, messages, tools, max_tokens)
    raise LLMError(f"Unknown LLM_PROVIDER '{provider}' in secrets.env.")
    


def _anthropic(system, messages, tools, max_tokens):
    if not settings.ANTHROPIC_API_KEY:
        raise LLMNotConnected("LLM_PROVIDER is anthropic, but ANTHROPIC_API_KEY is empty in secrets.env.")
    import anthropic

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    kwargs = {"model": settings.LLM_MODEL, "max_tokens": max_tokens, "system": system, "messages": messages}
    if tools:
        kwargs["tools"] = tools
    try:
        resp = client.messages.create(**kwargs)
    except anthropic.APIError as e:
        raise LLMError(f"Claude API error: {e}") from e

    content = []
    for block in resp.content:
        if block.type == "text":
            content.append({"type": "text", "text": block.text})
        elif block.type == "tool_use":
            content.append({"type": "tool_use", "id": block.id, "name": block.name, "input": block.input})
    return {
        "content": content,   # kept as-is in the transcript
        "text": "".join(b["text"] for b in content if b["type"] == "text"),
        "tool_calls": [b for b in content if b["type"] == "tool_use"],
        "stop_reason": resp.stop_reason,
        "usage": {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens},
    }