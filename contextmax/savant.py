"""Minimal SubQ Savant client for whole-package close review.

The key is read from the environment or a gitignored env file and is never
written to an artifact. Streaming is the default: long reasoning runs otherwise
sit idle past the gateway's read timeout.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import httpx

SAVANT_URL = "https://api.subq.ai/v1/chat/completions"
SAVANT_MODEL = "subq-savant-1.4"
DEFAULT_TIMEOUT_S = 2400.0


class SavantError(RuntimeError):
    """A Savant call failed before a usable completion was returned."""


def read_env_file(path: str | Path) -> dict[str, str]:
    values: dict[str, str] = {}
    p = Path(path)
    if not p.exists():
        return values
    for raw in p.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def resolve_key(env_file: str | Path = ".env") -> str:
    key = os.environ.get("SUBQ_API_KEY", "").strip()
    if key:
        return key
    key = read_env_file(env_file).get("SUBQ_API_KEY", "").strip()
    if not key:
        raise SavantError(f"SUBQ_API_KEY is not set and was not found in {env_file}")
    return key


def call(
    messages: list[dict[str, Any]],
    *,
    schema: dict[str, Any] | None = None,
    schema_name: str = "tieout_close_review",
    model: str = SAVANT_MODEL,
    reasoning_effort: str = "high",
    max_tokens: int = 64_000,
    stream: bool = True,
    api_key: str | None = None,
    env_file: str | Path = ".env",
    timeout_s: float = DEFAULT_TIMEOUT_S,
) -> dict[str, Any]:
    key = api_key or resolve_key(env_file)
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": stream,
        "reasoning_effort": reasoning_effort,
        "max_tokens": max_tokens,
    }
    if schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "strict": True,
                "schema": schema,
            },
        }

    request_meta = {
        "model": model,
        "reasoning_effort": reasoning_effort,
        "max_tokens": max_tokens,
        "stream": stream,
        "response_format": payload.get("response_format"),
        "message_roles": [m.get("role") for m in messages],
    }

    started = time.monotonic()
    try:
        with httpx.Client(timeout=httpx.Timeout(timeout_s, connect=30.0)) as client:
            if not stream:
                resp = client.post(
                    SAVANT_URL,
                    headers={
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                body = _parse_json_body(resp, started)
                return {
                    "status": resp.status_code,
                    "latency_s": round(time.monotonic() - started, 2),
                    "response": body,
                    "request": request_meta,
                }
            with client.stream(
                "POST",
                SAVANT_URL,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            ) as resp:
                if resp.status_code != 200:
                    resp.read()
                    _raise_http(resp)
                body = _consume_stream(resp)
    except httpx.HTTPError as exc:
        waited = time.monotonic() - started
        raise SavantError(f"transport failure after {waited:.1f}s: {exc}") from exc

    return {
        "status": 200,
        "latency_s": round(time.monotonic() - started, 2),
        "response": body,
        "request": request_meta,
    }


def message_text(result: dict[str, Any]) -> str:
    choices = (result.get("response") or {}).get("choices") or []
    if not choices:
        raise SavantError("response has no choices")
    message = choices[0].get("message") or {}
    text = message.get("content")
    if isinstance(text, list):
        text = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in text
        )
    if not isinstance(text, str) or not text.strip():
        raise SavantError("response has no assistant content")
    return text


def parse_json(result: dict[str, Any]) -> dict[str, Any]:
    text = message_text(result).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].lstrip()
    try:
        return json.loads(text)
    except ValueError as exc:
        raise SavantError(f"assistant content is not JSON: {text[:500]}") from exc


def _parse_json_body(resp: httpx.Response, started: float) -> dict[str, Any]:
    elapsed = time.monotonic() - started
    try:
        body = resp.json()
    except ValueError as exc:
        raise SavantError(
            f"HTTP {resp.status_code} returned non-JSON body after {elapsed:.1f}s"
        ) from exc
    if resp.status_code != 200:
        _raise_http(resp, body)
    return body


def _raise_http(resp: httpx.Response, body: Any | None = None) -> None:
    if body is None:
        try:
            body = resp.json()
        except ValueError:
            body = resp.text
    err = body.get("error") if isinstance(body, dict) else None
    raise SavantError(f"HTTP {resp.status_code}: {json.dumps(err or body)[:2000]}")


def _consume_stream(resp: httpx.Response) -> dict[str, Any]:
    content: list[str] = []
    reasoning: list[str] = []
    usage: dict[str, Any] | None = None
    finish_reason: str | None = None
    response_id: str | None = None
    model: str | None = None
    chunks = 0
    for line in resp.iter_lines():
        line = line.strip()
        if not line or line.startswith(":"):
            continue
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            event = json.loads(data)
        except ValueError:
            continue
        chunks += 1
        response_id = event.get("id") or response_id
        model = event.get("model") or model
        if event.get("usage"):
            usage = event["usage"]
        for choice in event.get("choices") or []:
            delta = choice.get("delta") or {}
            piece = delta.get("content")
            if isinstance(piece, str):
                content.append(piece)
            for key in ("reasoning", "reasoning_content"):
                piece = delta.get(key)
                if isinstance(piece, str):
                    reasoning.append(piece)
            finish_reason = choice.get("finish_reason") or finish_reason
    text = "".join(content)
    if not text:
        raise SavantError(
            f"stream ended after {chunks} chunks with no assistant content "
            f"(finish_reason={finish_reason!r})"
        )
    message: dict[str, Any] = {"role": "assistant", "content": text}
    if reasoning:
        message["reasoning"] = "".join(reasoning)
    body: dict[str, Any] = {
        "id": response_id,
        "model": model,
        "choices": [{"message": message, "finish_reason": finish_reason}],
    }
    if usage is not None:
        body["usage"] = usage
    return body
