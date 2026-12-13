#!/usr/bin/env python3
"""LiteLLM callback that logs per-response token usage without secrets.

The harness budget watcher can see exact harness-side calls, but verifier judge
calls happen in separate grading containers and are absent from trial token
totals. When the local LiteLLM proxy is used for judging, this callback appends
one sanitized JSON line per successful response so judge spend can be measured.
It intentionally does not log messages, API keys, request bodies, or tool output.
"""

import json
import os
import time
from typing import Any

try:
  from litellm.integrations import custom_logger
except ImportError:  # unit tests do not require LiteLLM

  class _CustomLogger:
    pass

  custom_logger = type("custom_logger", (), {"CustomLogger": _CustomLogger})

LOG_PATH = os.environ.get("PLE_PROXY_USAGE_LOG", "/tmp/ple_proxy_usage.jsonl")


def _get(obj: Any, name: str, default=None):
  """Reads a field from either a dictionary or an object."""
  if isinstance(obj, dict):
    return obj.get(name, default)
  return getattr(obj, name, default)


def _int(value):
  """Returns `value` as a non-negative integer, or zero when absent/invalid."""
  try:
    return max(0, int(value or 0))
  except (TypeError, ValueError):
    return 0


def usage_payload(model, response_obj, start_time=None, end_time=None, error=None):
  """Builds one sanitized usage record from a proxy response."""
  usage = _get(response_obj, "usage", {}) or {}
  details = _get(usage, "prompt_tokens_details", {}) or {}
  record = {
      "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
      "model": str(model or ""),
      "input_tokens": _int(_get(usage, "prompt_tokens")),
      "output_tokens": _int(_get(usage, "completion_tokens")),
      "cache_read_tokens": _int(_get(details, "cached_tokens")),
  }
  if start_time is not None and end_time is not None:
    try:
      record["latency_sec"] = round(max(0.0, float(end_time) - float(start_time)), 3)
    except (TypeError, ValueError):
      pass
  if error is not None:
    record["error"] = type(error).__name__
  return record


def append_usage(path, record):
  """Appends one JSON record, ignoring filesystem errors inside the proxy."""
  try:
    with open(path, "a", encoding="utf-8") as fh:
      fh.write(json.dumps(record, separators=(",", ":")) + "\n")
  except OSError:
    pass


class UsageJsonl(custom_logger.CustomLogger):
  """LiteLLM callback writing sanitized usage frames to JSONL."""

  async def async_log_success_event(
      self, kwargs, response_obj, start_time, end_time
  ):
    """Logs a successful async completion response."""
    append_usage(
        LOG_PATH,
        usage_payload(kwargs.get("model"), response_obj, start_time, end_time),
    )

  def log_success_event(self, kwargs, response_obj, start_time, end_time):
    """Logs a successful synchronous completion response."""
    append_usage(
        LOG_PATH,
        usage_payload(kwargs.get("model"), response_obj, start_time, end_time),
    )

  async def async_log_failure_event(
      self, kwargs, response_obj, start_time, end_time
  ):
    """Logs only the error class for failures; no request or secret content."""
    append_usage(
        LOG_PATH,
        usage_payload(
            kwargs.get("model"), {}, start_time, end_time, error=response_obj
        ),
    )


instance = UsageJsonl()
