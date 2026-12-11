"""Local Responses API bridge for NVIDIA's OpenAI-compatible Chat Completions API.

This server binds to localhost only. It reads credentials from the user's
secret file and never returns or logs their values.
"""

from __future__ import annotations

import json
import hmac
import os
import time
import uuid
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
SECRET_FILE = Path.home() / ".config" / "nvidia" / "agent.env"


def load_secret_file(path: Path = SECRET_FILE) -> dict[str, str]:
    """Read simple dotenv assignments without printing or persisting values."""
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return values
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if name in {"NVIDIA_API_KEY", "NVIDIA_GATEWAY_API_KEY"}:
            if name in values:
                raise HTTPException(status_code=503, detail=f"{name} appears more than once in the local secret file.")
            values[name] = value
    return values


app = FastAPI(title="Local NVIDIA Responses Gateway", docs_url=None, redoc_url=None)


def _credentials() -> tuple[str, str]:
    secrets = load_secret_file()
    nvidia_key = os.environ.get("NVIDIA_API_KEY") or secrets.get("NVIDIA_API_KEY", "")
    gateway_key = os.environ.get("NVIDIA_GATEWAY_API_KEY") or secrets.get(
        "NVIDIA_GATEWAY_API_KEY", ""
    )
    if not nvidia_key or nvidia_key.strip().lower() in {"your_key_here", "<your_api_key>"}:
        raise HTTPException(status_code=503, detail="NVIDIA_API_KEY is not configured in the local secret file.")
    if not gateway_key or gateway_key.strip().lower() in {"your_key_here", "<your_api_key>"}:
        raise HTTPException(status_code=503, detail="NVIDIA_GATEWAY_API_KEY is not configured in the local secret file.")
    return nvidia_key, gateway_key


def _messages(payload: dict[str, Any]) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    instructions = payload.get("instructions")
    if instructions:
        messages.append({"role": "system", "content": instructions})
    prompt = payload.get("input", "")
    if isinstance(prompt, str):
        messages.append({"role": "user", "content": prompt})
    elif isinstance(prompt, list):
        for item in prompt:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            if role in {"system", "developer", "user", "assistant"}:
                content = item.get("content", "")
                if isinstance(content, list):
                    content = [
                        {"type": "text", "text": part.get("text", "")}
                        for part in content
                        if isinstance(part, dict) and part.get("type") in {"input_text", "output_text", "text"}
                    ]
                messages.append({"role": "system" if role == "developer" else role, "content": content})
            elif item.get("type") == "function_call":
                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": item.get("call_id", ""),
                        "type": "function",
                        "function": {
                            "name": item.get("name", ""),
                            "arguments": item.get("arguments", "{}"),
                        },
                    }],
                })
            elif item.get("type") == "function_call_output":
                messages.append({
                    "role": "tool",
                    "tool_call_id": item.get("call_id", ""),
                    "content": item.get("output", ""),
                })
    if not messages:
        raise HTTPException(status_code=400, detail="Request must include a non-empty input.")
    return messages


def _chat_payload(body: dict[str, Any]) -> dict[str, Any]:
    chat: dict[str, Any] = {
        "model": body.get("model") or DEFAULT_MODEL,
        "messages": _messages(body),
        "stream": False,
    }
    for source, target in (("temperature", "temperature"), ("top_p", "top_p"),
                           ("presence_penalty", "presence_penalty"),
                           ("frequency_penalty", "frequency_penalty"),
                           ("stop", "stop"), ("seed", "seed")):
        if source in body:
            chat[target] = body[source]
    if "max_output_tokens" in body:
        chat["max_tokens"] = body["max_output_tokens"]
    elif "max_tokens" in body:
        chat["max_tokens"] = body["max_tokens"]
    tools = body.get("tools")
    if isinstance(tools, list):
        chat_tools = []
        for tool in tools:
            if isinstance(tool, dict) and tool.get("type") == "function":
                function = tool.get("function", tool)
                chat_tools.append({"type": "function", "function": function})
        if chat_tools:
            chat["tools"] = chat_tools
    if "tool_choice" in body:
        tool_choice = body["tool_choice"]
        if isinstance(tool_choice, dict) and tool_choice.get("type") == "function":
            chat["tool_choice"] = {
                "type": "function",
                "function": {"name": tool_choice.get("name", "")},
            }
        else:
            chat["tool_choice"] = tool_choice
    text_format = body.get("text", {}).get("format") if isinstance(body.get("text"), dict) else None
    if isinstance(text_format, dict):
        if text_format.get("type") == "json_object":
            chat["response_format"] = {"type": "json_object"}
        elif text_format.get("type") == "json_schema":
            chat["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": text_format.get("name", "response"),
                    "schema": text_format.get("schema", {}),
                    "strict": text_format.get("strict", False),
                },
            }
    return chat


async def _request_upstream(payload: dict[str, Any], api_key: str) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=20.0)) as client:
            response = await client.post(
                NVIDIA_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
            )
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Could not reach the configured NVIDIA endpoint.") from None
    if response.is_error:
        # Do not forward provider bodies because they can contain sensitive request metadata.
        raise HTTPException(status_code=502, detail=f"NVIDIA endpoint returned HTTP {response.status_code}.")
    try:
        return response.json()
    except ValueError:
        raise HTTPException(status_code=502, detail="NVIDIA endpoint returned an invalid response.") from None


def _as_response(chat_result: dict[str, Any]) -> dict[str, Any]:
    choice = (chat_result.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    output: list[dict[str, Any]] = []
    for tool_call in message.get("tool_calls") or []:
        function = tool_call.get("function") or {}
        output.append({
            "id": f"fc_{uuid.uuid4().hex}",
            "type": "function_call",
            "status": "completed",
            "call_id": tool_call.get("id", f"call_{uuid.uuid4().hex}"),
            "name": function.get("name", ""),
            "arguments": function.get("arguments", "{}"),
        })
    content = message.get("content")
    if content:
        output.append({
            "id": f"msg_{uuid.uuid4().hex}",
            "type": "message",
            "status": "completed",
            "role": "assistant",
            "content": [{"type": "output_text", "text": content, "annotations": []}],
        })
    usage = chat_result.get("usage") or {}
    return {
        "id": chat_result.get("id", f"resp_{uuid.uuid4().hex}"),
        "object": "response",
        "created_at": int(time.time()),
        "status": "completed",
        "error": None,
        "incomplete_details": None,
        "model": chat_result.get("model", DEFAULT_MODEL),
        "output": output,
        "parallel_tool_calls": True,
        "temperature": None,
        "tool_choice": "auto",
        "tools": [],
        "top_p": None,
        "max_output_tokens": None,
        "usage": {
            "input_tokens": usage.get("prompt_tokens", 0),
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens": usage.get("completion_tokens", 0),
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": usage.get("total_tokens", 0),
        },
    }


def _sse_events(response: dict[str, Any]):
    """Emit standard Responses lifecycle events for clients requesting SSE."""
    rid = response["id"]
    yield f"event: response.created\ndata: {json.dumps({'type': 'response.created', 'response': {**response, 'status': 'in_progress', 'output': []}})}\n\n"
    for index, item in enumerate(response["output"]):
        yield f"event: response.output_item.added\ndata: {json.dumps({'type': 'response.output_item.added', 'output_index': index, 'item': item})}\n\n"
        if item["type"] == "message":
            content = item["content"][0]
            yield f"event: response.content_part.added\ndata: {json.dumps({'type': 'response.content_part.added', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'part': {'type': 'output_text', 'text': '', 'annotations': []}})}\n\n"
            yield f"event: response.output_text.delta\ndata: {json.dumps({'type': 'response.output_text.delta', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'delta': content['text']})}\n\n"
            yield f"event: response.output_text.done\ndata: {json.dumps({'type': 'response.output_text.done', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'text': content['text']})}\n\n"
            yield f"event: response.content_part.done\ndata: {json.dumps({'type': 'response.content_part.done', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'part': content})}\n\n"
        yield f"event: response.output_item.done\ndata: {json.dumps({'type': 'response.output_item.done', 'output_index': index, 'item': item})}\n\n"
    yield f"event: response.completed\ndata: {json.dumps({'type': 'response.completed', 'response': response})}\n\n"


@app.get("/health")
async def health():
    return {"status": "ok", "provider": "NVIDIA via local Responses bridge", "model": DEFAULT_MODEL}


def _authorize(authorization: str | None) -> tuple[str, str]:
    nvidia_key, gateway_key = _credentials()
    supplied = authorization.removeprefix("Bearer ") if authorization else ""
    if not supplied or not hmac.compare_digest(supplied, gateway_key):
        raise HTTPException(status_code=401, detail="Invalid gateway credentials.")
    return nvidia_key, gateway_key


@app.get("/v1/models")
async def models(authorization: str | None = Header(default=None)):
    _authorize(authorization)
    return {"object": "list", "data": [{"id": DEFAULT_MODEL, "object": "model", "created": 0, "owned_by": "nvidia"}]}


@app.post("/v1/responses")
async def responses(request: Request, authorization: str | None = Header(default=None)):
    nvidia_key, _ = _authorize(authorization)
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Request body must be valid JSON.") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")
    result = await _request_upstream(_chat_payload(body), nvidia_key)
    response = _as_response(result)
    if body.get("stream"):
        return StreamingResponse(_sse_events(response), media_type="text/event-stream")
    return JSONResponse(response)
