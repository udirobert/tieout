"""Small auditable helper for Fireworks serverless LoRA (SMI) resources.

`status` is read-only. `load` and `unload` are explicit mutations intended to
be run only as part of an approved evaluation plan. The helper never prints the
API key and refuses to unload a copy whose backing model does not match
`--expected-model`.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent

DEFAULT_ACCOUNT = "papajams"


def load_env() -> None:
    for env_path in (REPO / ".env", ROOT / ".env"):
        if not env_path.exists():
            continue
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def as_dict(obj) -> dict:
    if isinstance(obj, dict):
        return dict(obj)
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return dict(obj)


def make_client():
    load_env()
    if not os.environ.get("FIREWORKS_API_KEY"):
        raise RuntimeError("FIREWORKS_API_KEY is not set in the environment or .env")
    try:
        from fireworks import Fireworks
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "the fireworks SDK is not installed in this Python environment; "
            "use the cookbook training venv python (for example <cookbook>/training/.venv/bin/python)"
        ) from exc

    return Fireworks(api_key=os.environ["FIREWORKS_API_KEY"])


def copy_row(row) -> dict:
    data = as_dict(row)
    return {
        "name": data.get("name"),
        "model": data.get("model"),
        "state": data.get("state"),
        "serverless": data.get("serverless"),
        "deployment": data.get("deployment"),
    }


def deployment_row(row) -> dict:
    data = as_dict(row)
    return {
        "name": data.get("name"),
        "state": data.get("state"),
        "model": data.get("model"),
    }


def status_payload(fw, account: str) -> dict:
    copies = [copy_row(row) for row in fw.lora.list(account_id=account)]
    deployments = [deployment_row(row) for row in fw.deployments.list(account_id=account)]
    return {
        "serverless_lora_copies": copies,
        "deployments": deployments,
    }


def model_resource(account: str, model_id: str) -> str:
    if model_id.startswith("accounts/"):
        return model_id
    return f"accounts/{account}/models/{model_id}"


def deployed_id(name: str) -> str:
    return str(name).rsplit("/", 1)[-1]


def write_json(path: str, payload: dict) -> None:
    if not path:
        return
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, default=str))


def cmd_status(args) -> int:
    fw = make_client()
    payload = status_payload(fw, args.account)
    print(json.dumps(payload, indent=2, default=str))
    write_json(args.out, payload)
    return 0


def wait_deployed(fw, account: str, deployed: dict, timeout_s: int) -> dict:
    copy_id = deployed_id(deployed["name"])
    deadline = time.time() + timeout_s
    row = deployed
    while time.time() < deadline:
        state = row.get("state")
        if state == "DEPLOYED":
            return row
        if state in {"FAILED", "DELETED", "EXPIRED"}:
            raise RuntimeError(f"SMI copy entered state {state}")
        time.sleep(5)
        row = copy_row(fw.lora.get(copy_id, account_id=account))
    raise RuntimeError(f"timed out waiting for SMI copy to deploy; last state {row.get('state')}")


def cmd_load(args) -> int:
    fw = make_client()
    before = status_payload(fw, args.account)
    model = model_resource(args.account, args.model)
    row = copy_row(fw.lora.load(account_id=args.account, model=model, serverless=True))
    row = wait_deployed(fw, args.account, row, args.timeout_s)
    payload = {
        "action": "load_smi",
        "approval": args.approval_quote,
        "account": args.account,
        "model": model,
        "deployed_model_name": row["name"],
        "deployed_model_id": deployed_id(row["name"]),
        "state": row["state"],
        "preexisting_serverless_copies": before["serverless_lora_copies"],
        "note": "only this copy is approved for post-eval unload; preexisting copies must not be touched",
    }
    print(json.dumps(payload, indent=2, default=str))
    write_json(args.out, payload)
    return 0


def cmd_unload(args) -> int:
    fw = make_client()
    expected = model_resource(args.account, args.expected_model)
    row = copy_row(fw.lora.get(args.deployed_model_id, account_id=args.account))
    if row.get("model") != expected:
        raise RuntimeError(
            f"refusing to unload {args.deployed_model_id}: backing model {row.get('model')} != {expected}"
        )
    fw.lora.unload(args.deployed_model_id, account_id=args.account)
    time.sleep(2)
    after = status_payload(fw, args.account)
    remaining = [copy for copy in after["serverless_lora_copies"] if copy["name"] == row["name"]]
    payload = {
        "action": "unload_smi",
        "approval": args.approval_quote,
        "unloaded_deployed_model_name": row["name"],
        "unloaded_deployed_model_id": args.deployed_model_id,
        "final_copy_row": remaining[0] if remaining else None,
        "remaining_serverless_copies": after["serverless_lora_copies"],
        "deployments": after["deployments"],
    }
    print(json.dumps(payload, indent=2, default=str))
    write_json(args.out, payload)
    return 0


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    def common(p):
        p.add_argument("--account", default=DEFAULT_ACCOUNT)
        p.add_argument("--out", default="")
        p.add_argument("--approval-quote", default="")
    status = sub.add_parser("status")
    common(status)
    load = sub.add_parser("load")
    common(load)
    load.add_argument("--model", required=True, help="model id or full accounts/... model resource")
    load.add_argument("--timeout-s", type=int, default=180)
    unload = sub.add_parser("unload")
    common(unload)
    unload.add_argument("--deployed-model-id", required=True)
    unload.add_argument("--expected-model", required=True)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        if args.command == "status":
            return cmd_status(args)
        if args.command in {"load", "unload"} and not args.approval_quote:
            raise RuntimeError("--approval-quote is required for SMI mutations")
        if args.command == "load":
            return cmd_load(args)
        if args.command == "unload":
            return cmd_unload(args)
        raise RuntimeError(f"unknown command {args.command}")
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        print(f"error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
