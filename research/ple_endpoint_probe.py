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


def run_probes(
    base_url,
    api_key,
    model,
    reasoning_effort=None,
    max_output_tokens=64,
    vision=False,
    timeout=60,
):
  """Runs the small text, tool-schema, and optional vision probe sequence."""
  probes = {}
  text_body = payload(
      model,
      [{"role": "user", "content": "Reply exactly: ENDPOINT_PROBE_OK"}],
      max_output_tokens,
      reasoning_effort,
  )
  probes["text"] = summarize_response(
      post_chat(base_url, api_key, text_body, timeout)
  )

  tool_body = payload(
      model,
      [{
          "role": "user",
          "content": (
              "Call the probe_echo tool once with text=PLE_PROBE, then stop."
          ),
      }],
      max_output_tokens,
      reasoning_effort,
      tools=[echo_tool()],
      tool_choice="auto",
  )
  probes["tools"] = summarize_response(
      post_chat(base_url, api_key, tool_body, timeout)
  )

  if vision:
    vision_body = payload(
        model,
        [{
            "role": "user",
            "content": [
                {"type": "text", "text": "What color is the attached square?"},
                {
                    "type": "image_url",
                    "image_url": {"url": png_data_url()},
                },
            ],
        }],
        max_output_tokens,
        reasoning_effort,
    )
    probes["vision"] = summarize_response(
        post_chat(base_url, api_key, vision_body, timeout)
    )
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
  parser.add_argument("--timeout", type=int, default=60)
  args = parser.parse_args(argv)

  import os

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
  )
  print(json.dumps(result, indent=2, sort_keys=True))
  return 0 if all(v.get("ok") for v in result.values()) else 1


if __name__ == "__main__":
  sys.exit(main())
