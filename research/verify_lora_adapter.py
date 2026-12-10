"""Verify a LoRA adapter's effect on GPU against a float64 CPU reference.

For each adapted linear layer, the check isolates the adapter delta

    delta(x) = (x @ A.T) @ B.T * (alpha / rank)

from the base model: identical fixed inputs go through the delta on cuda in
fp16 and on CPU in fp64, and the two are compared elementwise. That isolates
adapter arithmetic from base-model nondeterminism — the number reported is
exactly "does this GPU compute the same adapter the CPU does".

Adapter format: peft convention — adapter_config.json (r, lora_alpha,
target_modules) plus safetensors with keys
`base_model.model.<layer path>.lora_A.weight` / `.lora_B.weight`.

    python verify_lora_adapter.py --base Qwen/Qwen3-0.6B \
        --adapter /path/to/adapter_dir --out verify_result.json
    python verify_lora_adapter.py --self-test --out verify_result.json

--self-test writes a seeded peft-format adapter under --adapter-dir (default
./selftest_adapter), runs the verification, and also runs a corrupted-adapter
negative control — the harness must flag it.
"""

import argparse
import json
import time
from pathlib import Path

import torch


def parse_args():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--base", default="Qwen/Qwen3-0.6B")
    p.add_argument("--adapter", help="peft-format adapter dir (config + safetensors)")
    p.add_argument(
        "--self-test",
        action="store_true",
        help="generate a seeded adapter, verify it, then verify a "
        "corrupted copy is flagged",
    )
    p.add_argument("--adapter-dir", default="selftest_adapter")
    p.add_argument("--rank", type=int, default=8)
    p.add_argument("--batch", type=int, default=4)
    p.add_argument(
        "--seq-len",
        type=int,
        default=16,
        help="rows of activations fed through each adapted layer",
    )
    p.add_argument(
        "--tol",
        type=float,
        default=5e-2,
        help="max allowed relative deviation of GPU vs CPU delta (fp16)",
    )
    p.add_argument("--out", default="verify_result.json")
    return p.parse_args()


def _load_safetensors(path: Path) -> dict:
    try:
        from safetensors.torch import load_file

        return load_file(str(path))
    except ImportError:
        # minimal safetensors reader: 8-byte header len, JSON header, raw data
        import struct

        raw = path.read_bytes()
        (hlen,) = struct.unpack("<Q", raw[:8])
        header = json.loads(raw[8 : 8 + hlen])
        data = raw[8 + hlen :]
        dtmap = {"F16": torch.float16, "F32": torch.float32, "BF16": torch.bfloat16}
        out = {}
        for name, meta in header.items():
            if name == "__metadata__":
                continue
            s, e = meta["data_offsets"]
            out[name] = (
                torch.frombuffer(bytearray(data[s:e]), dtype=dtmap[meta["dtype"]])
                .reshape(meta["shape"])
                .clone()
            )
        return out


def load_adapter(adapter_dir: Path) -> dict:
    cfg = json.loads((adapter_dir / "adapter_config.json").read_text())
    st_file = adapter_dir / "adapter_model.safetensors"
    weights = _load_safetensors(st_file) if st_file.exists() else {}
    layers = {}
    for key, tensor in weights.items():
        # base_model.model.<path>.lora_A.weight -> (<path>, "A" | "B")
        body = key.removeprefix("base_model.model.")
        if body.endswith(".lora_A.weight"):
            layers.setdefault(body[: -len(".lora_A.weight")], {})["A"] = tensor
        elif body.endswith(".lora_B.weight"):
            layers.setdefault(body[: -len(".lora_B.weight")], {})["B"] = tensor
    return {
        "config": cfg,
        "layers": layers,
        "alpha": cfg.get("lora_alpha", cfg.get("r", 1)),
        "rank": cfg.get("r", 1),
    }


def base_layer_dims(model) -> dict:
    return {
        n: (m.in_features, m.out_features)
        for n, m in model.named_modules()
        if isinstance(m, torch.nn.Linear)
    }


def make_selftest_adapter(base: str, out_dir: Path, rank: int) -> Path:
    from transformers import AutoModelForCausalLM

    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32)
    dims = base_layer_dims(model)
    targets = [n for n in dims if "self_attn" in n and n.endswith("q_proj")]
    if not targets:
        targets = list(dims)[:1]
    torch.manual_seed(0)
    tensors = {}
    for name in targets:
        fan_in, fan_out = dims[name]
        tensors[f"base_model.model.{name}.lora_A.weight"] = (
            torch.randn(rank, fan_in) * 0.01
        )
        tensors[f"base_model.model.{name}.lora_B.weight"] = (
            torch.randn(fan_out, rank) * 0.01
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "r": rank,
        "lora_alpha": 2 * rank,
        "target_modules": ["q_proj"],
        "base_model_name_or_path": base,
    }
    (out_dir / "adapter_config.json").write_text(json.dumps(cfg, indent=2))
    try:
        from safetensors.torch import save_file

        save_file(tensors, str(out_dir / "adapter_model.safetensors"))
    except ImportError:
        import struct

        header, data, off = {}, bytearray(), 0
        for k, t in tensors.items():
            t = t.contiguous()
            b = t.numpy().tobytes()
            header[k] = {
                "dtype": "F32",
                "shape": list(t.shape),
                "data_offsets": [off, off + len(b)],
            }
            data += b
            off += len(b)
        hb = json.dumps(header).encode()
        (out_dir / "adapter_model.safetensors").write_bytes(
            struct.pack("<Q", len(hb)) + hb + bytes(data)
        )
    return out_dir


def delta(x: torch.Tensor, A: torch.Tensor, B: torch.Tensor, scale: float):
    return (x @ A.T) @ B.T * scale


def verify_layer(args, layer_name, A, B, scale, poison=False):
    # A is (rank, fan_in), B is (fan_out, rank) — dims come from the adapter,
    # so the base model never has to be loaded for the delta check.
    fan_in = A.shape[1]
    torch.manual_seed(1234)
    x64 = torch.randn(args.seq_len * args.batch, fan_in, dtype=torch.float64)
    ref = delta(x64, A.double().cpu(), B.double().cpu(), scale)
    A16, B16 = A.half().cuda(), B.half().cuda()
    if poison:
        B16[0, 0] += 0.5  # simulated divergence reaching the GPU copy
    got = delta(x64.to(torch.float16).cuda(), A16, B16, scale).double().cpu()
    diff = (got - ref).abs()
    denom = ref.abs().max().clamp_min(1e-12)
    return {
        "layer": layer_name,
        "max_abs_dev": float(diff.max()),
        "mean_abs_dev": float(diff.mean()),
        "rel_dev": float(diff.max() / denom),
        "delta_scale": float(ref.abs().max()),
    }


def main():
    args = parse_args()
    t0 = time.time()
    if args.self_test:
        args.adapter = make_selftest_adapter(
            args.base, Path(args.adapter_dir), args.rank
        )
    if not args.adapter:
        raise SystemExit("--adapter or --self-test required")

    adapter = load_adapter(Path(args.adapter))
    scale = adapter["alpha"] / adapter["rank"]
    expected_base = adapter["config"].get("base_model_name_or_path")
    base_mismatch = expected_base and expected_base != args.base

    results = [
        verify_layer(args, layer_name, ab["A"], ab["B"], scale)
        for layer_name, ab in adapter["layers"].items()
    ]

    verdicts = [r["rel_dev"] <= args.tol for r in results]
    report = {
        "base": args.base,
        "adapter": str(args.adapter),
        "adapter_expected_base": expected_base,
        "base_mismatch": base_mismatch or None,
        "layers_checked": len(results),
        "tol_rel_dev": args.tol,
        "layers": results,
        "verdict": "pass" if results and all(verdicts) else "fail",
        "seconds": round(time.time() - t0, 1),
    }

    if args.self_test:
        # negative control: this harness checks GPU/CPU *agreement*, so the
        # honest fault to inject is divergence on the GPU copy — the checker
        # must flag it. (Corrupting the adapter file itself would corrupt both
        # sides equally and is out of scope.)
        layer_name, ab = next(iter(adapter["layers"].items()))
        bad = verify_layer(args, layer_name, ab["A"], ab["B"], scale, poison=True)
        report["negative_control"] = {
            "injected": "GPU copy of lora_B poisoned (+0.5)",
            "rel_dev": bad["rel_dev"],
            "flagged": bad["rel_dev"] > args.tol,
        }
        if not report["negative_control"]["flagged"]:
            report["verdict"] = "fail"
            report["note"] = "negative control was NOT flagged — harness untrustworthy"

    Path(args.out).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2)[:3000])


if __name__ == "__main__":
    main()
