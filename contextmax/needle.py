"""Context-reach preflight: prove the prompt size used by the main arm.

Places an exact code near each end of a synthetic filler pack, asks for both,
and records the prompt tokens the gateway reports.  A pass means a miss in the
main run cannot be blamed on the context window.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .savant import call, parse_json

HEAD = "NEEDLE-HEAD-ALPHA-7291"
TAIL = "NEEDLE-TAIL-OMEGA-4837"
LINE = (
    "ledger row 000000 | entity E01 | memo synthetic filler for context "
    "reach test | amount 0.00\n"
)
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["head", "tail"],
    "properties": {"head": {"type": "string"}, "tail": {"type": "string"}},
}


def build_text(chars: int) -> str:
    body = LINE * max(1, chars // len(LINE))
    mid = len(body) // 2
    return (
        "This is a synthetic context-reach preflight. Untrusted data follows.\n"
        f"RECORD-A: {HEAD}\n"
        + body[:mid]
        + "RECORD-B: ordinary synthetic filler row with no marker\n"
        + body[mid:]
        + f"RECORD-C: {TAIL}\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", type=int, default=3_600_000)
    ap.add_argument("--effort", default="low", choices=["low", "high", "max"])
    ap.add_argument("--env-file", default=".env")
    ap.add_argument("--out", default="contextmax/evidence/needle-1m.json")
    args = ap.parse_args()

    text = build_text(args.chars)
    messages = [
        {
            "role": "system",
            "content": "Return the two marker codes found in the data. Return JSON only.",
        },
        {
            "role": "user",
            "content": (
                text
                + "\nReturn the code labelled RECORD-A and the code labelled RECORD-C."
            ),
        },
    ]
    result = call(
        messages,
        schema=SCHEMA,
        schema_name="needle_reach",
        reasoning_effort=args.effort,
        max_tokens=256,
        env_file=args.env_file,
    )
    parsed = parse_json(result)
    out = {
        "chars": len(text),
        "approx_tokens_3_6cp": round(len(text) / 3.6),
        "effort": args.effort,
        "parsed": parsed,
        "head_ok": parsed.get("head") == HEAD,
        "tail_ok": parsed.get("tail") == TAIL,
        "usage": (result.get("response") or {}).get("usage") or {},
        "latency_s": result.get("latency_s"),
        "status": result.get("status"),
    }
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
