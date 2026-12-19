#!/usr/bin/env python3
"""Tiny OpenAI-compatible endpoint compatibility probe for PLE model selection.

Sends at most a few deliberately small chat-completion requests using the same
parameter shapes the harness depends on (`reasoning_effort`,
`max_completion_tokens`, function tools, and optional image_url blocks). The
probe never prints API keys. Running it is a paid model call; use only after
explicit owner approval.
"""

import argparse
import base64
import json
import os
import secrets
import struct
import sys
import urllib.error
import urllib.request
import zlib


def png_data_url(width=8, height=8, rgb=(220, 0, 0)):
  """Builds a small true-color PNG data URL without external dependencies."""

  def chunk(kind, payload):
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )

  scanline = b"\x00" + bytes(rgb) * width
  raw = scanline * height
  png = (
      b"\x89PNG\r\n\x1a\n"
      + chunk(
          b"IHDR",
          struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0),
      )
      + chunk(b"IDAT", zlib.compress(raw))
      + chunk(b"IEND", b"")
  )
  return "data:image/png;base64," + base64.b64encode(png).decode()


def payload(
    model,
    messages,
    max_output_tokens,
    reasoning_effort=None,
    tools=None,
    tool_choice=None,
):
  """Builds the harness-shaped chat-completions payload."""
  body = {
      "model": model,
      "messages": messages,
      "max_completion_tokens": max_output_tokens,
  }
  if reasoning_effort:
    body["reasoning_effort"] = reasoning_effort
  if tools is not None:
    body["tools"] = tools
  if tool_choice is not None:
    body["tool_choice"] = tool_choice
  return body


def echo_tool():
  """Returns one minimal OpenAI function tool compatible with the harness."""
  return {
      "type": "function",
      "function": {
          "name": "probe_echo",
          "description": "Echo a short probe string.",
          "parameters": {
              "type": "object",
              "properties": {"text": {"type": "string"}},
              "required": ["text"],
          },
      },
  }


def post_chat(base_url, api_key, body, timeout=60):
  """Posts one chat-completion request and returns a sanitized result dict."""
  url = base_url.rstrip("/") + "/chat/completions"
  req = urllib.request.Request(
      url,
      data=json.dumps(body).encode(),
      headers={
          "Authorization": "Bearer " + api_key,
          "Content-Type": "application/json",
      },
      method="POST",
  )
  try:
    with urllib.request.urlopen(req, timeout=timeout) as response:
      return {
          "ok": True,
          "status": response.status,
          "body": json.loads(response.read().decode()),
      }
  except urllib.error.HTTPError as exc:
    raw = exc.read().decode(errors="replace")[:1200]
    try:
      parsed = json.loads(raw)
    except ValueError:
      parsed = {"raw": raw}
    return {"ok": False, "status": exc.code, "error": parsed}
  except (OSError, TimeoutError, ValueError) as exc:
    return {"ok": False, "status": None, "error": type(exc).__name__ + ": " + str(exc)[:400]}


def summarize_response(result):
  """Reduces a chat-completion response to compatibility-relevant fields."""
  if not result.get("ok"):
    return {
        "ok": False,
        "status": result.get("status"),
        "error": result.get("error"),
    }
  body = result.get("body") or {}
  choice = (body.get("choices") or [{}])[0]
  message = choice.get("message") or {}
  usage = body.get("usage") or {}
  details = usage.get("prompt_tokens_details") or {}
  return {
      "ok": True,
      "status": result.get("status"),
      "finish_reason": choice.get("finish_reason"),
      "content_excerpt": (message.get("content") or "")[:240],
      "tool_calls": len(message.get("tool_calls") or []),
      "input_tokens": usage.get("prompt_tokens"),
      "output_tokens": usage.get("completion_tokens"),
      "cache_read_tokens": details.get("cached_tokens", 0),
  }


def strict_reply(result, expected=None):
  """Return safe diagnostics and, only for a valid call, the full assistant turn."""
  def obj(value):
    return value if isinstance(value, dict) else {}

  body = obj(result.get("body"))
  choices = body.get("choices")
  choice = obj(choices[0]) if isinstance(choices, list) and len(choices) == 1 else {}
  turn = obj(choice.get("message"))
  usage = obj(body.get("usage"))
  reason = choice.get("finish_reason")
  calls = turn.get("tool_calls")
  info = {
      "ok": False, "status": result.get("status"),
      "finish_reason": reason if reason in ("stop", "tool_calls", "length", "content_filter") else "other",
      "tool_calls": len(calls) if isinstance(calls, list) else 0,
      "input_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens"),
      "cache_read_tokens": obj(usage.get("prompt_tokens_details")).get("cached_tokens", 0),
      "reasoning_tokens": obj(usage.get("completion_tokens_details")).get("reasoning_tokens"),
  }
  for field in ("input_tokens", "output_tokens", "cache_read_tokens", "reasoning_tokens"):
    if type(info[field]) is not int or info[field] < 0:
      info[field] = None
  if not result.get("ok"):
    info["error"] = "request_failed"
  elif reason == "length":
    info["error"] = "inconclusive_token_limit"
  elif turn.get("role") != "assistant":
    info["error"] = "invalid_assistant_message"
  elif expected is not None:
    text = turn.get("content")
    if reason == "stop" and (calls is None or calls == []) and isinstance(text, str) and text.strip() == expected:
      info["ok"] = True
    else:
      info["error"] = "unexpected_answer"
  else:
    call = obj(calls[0]) if isinstance(calls, list) and len(calls) == 1 else {}
    fn = obj(call.get("function"))
    args = fn.get("arguments")
    try:
      parsed = json.loads(args) if isinstance(args, str) else None
    except (ValueError, RecursionError):
      parsed = None
    if (reason == "tool_calls" and call.get("type") == "function"
        and isinstance(call.get("id"), str) and call["id"].strip()
        and fn.get("name") == "probe_echo" and parsed == {"text": "PLE_PROBE"}):
      info["ok"] = True
      return info, turn
    info["error"] = "invalid_echo_call"
  return info, None


def run_probes(
    base_url,
    api_key,
    model,
    reasoning_effort=None,
    max_output_tokens=64,
    vision=False,
    timeout=60,
    tool_roundtrip=False,
):
  """Runs the small text, tool-schema, and optional vision probe sequence."""
  probes = {}

  def check(name, body, expected=None):
    result = post_chat(base_url, api_key, body, timeout)
    if not tool_roundtrip:
      probes[name] = summarize_response(result)
      return None
    info, turn = strict_reply(result, expected)
    info["requested_effort"] = reasoning_effort or "omitted"
    probes[name] = info
    return turn

  text_body = payload(
      model,
      [{"role": "user", "content": "Reply exactly: ENDPOINT_PROBE_OK"}],
      max_output_tokens,
      reasoning_effort,
  )
  check("text", text_body, "ENDPOINT_PROBE_OK")
  if tool_roundtrip and not probes["text"]["ok"]:
    return probes

  tool_body = payload(
      model,
      [{
          "role": "user",
          "content": (
              "Call probe_echo once with text=PLE_PROBE. After the tool responds, reply with exactly the receipt in its result, nothing else."
              if tool_roundtrip else
              "Call the probe_echo tool once with text=PLE_PROBE, then stop."
          ),
      }],
      max_output_tokens,
      reasoning_effort,
      tools=[echo_tool()],
      tool_choice="auto",
  )
  turn = check("tools", tool_body)
  if tool_roundtrip:
    if turn is None:
      return probes
    # Preserve provider-specific thought signatures and require evidence of the return leg.
    receipt = "ACK_" + secrets.token_hex(6)
    followup = dict(tool_body, messages=[*tool_body["messages"], turn, {
        "role": "tool", "tool_call_id": turn["tool_calls"][0]["id"],
        "content": json.dumps({"text": "PLE_PROBE", "receipt": receipt}),
    }])
    check("tool_roundtrip", followup, receipt)
    if not probes["tool_roundtrip"]["ok"]:
      return probes

  if vision:
    vision_body = payload(
        model,
        [{
            "role": "user",
            "content": [
                {"type": "text", "text": (
                    "What color is the square? Reply with one lowercase color word only."
                    if tool_roundtrip else
                    "What color is the attached square?"
                )},
                {
                    "type": "image_url",
                    "image_url": {"url": png_data_url()},
                },
            ],
        }],
        max_output_tokens,
        reasoning_effort,
    )
    check("vision", vision_body, "red")
  return probes


def main(argv=None):
  parser = argparse.ArgumentParser(
      description=(
          "Probe an OpenAI-compatible endpoint with tiny paid requests using "
          "the harness's parameter shapes. Never prints API keys."
      )
  )
  parser.add_argument("--base-url", required=True)
  parser.add_argument("--api-key-env", required=True)
  parser.add_argument("--model", required=True)
  parser.add_argument("--reasoning-effort", default=None)
  parser.add_argument("--max-output-tokens", type=int, default=64)
  parser.add_argument("--vision", action="store_true")
  parser.add_argument(
      "--tool-roundtrip",
      action="store_true",
      help=(
          "Strict text/tool/optional vision validation; sends one additional "
          "chat request on a valid tool call."
      ),
  )
  parser.add_argument("--timeout", type=int, default=60)
  args = parser.parse_args(argv)

  key = os.environ.get(args.api_key_env, "")
  if not key:
    parser.error(f"environment variable {args.api_key_env} is not set")
  result = run_probes(
      args.base_url,
      key,
      args.model,
      reasoning_effort=args.reasoning_effort,
      max_output_tokens=args.max_output_tokens,
      vision=args.vision,
      timeout=args.timeout,
      tool_roundtrip=args.tool_roundtrip,
  )
  print(json.dumps(result, indent=2, sort_keys=True))
  return 0 if all(v.get("ok") for v in result.values()) else 1


if __name__ == "__main__":
  sys.exit(main())
