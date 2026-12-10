"""Bounded capability smoke for the Shadeform Quadro RTX 6000 (sm_75, 24 GB).

Three checks, all small enough to fit beside another tenant's resident VRAM:

  1. fp16/fp32/bf16 matmul correctness vs a float64 CPU reference.
  2. transformers fp16 generate on a small Qwen3 model — the family our
     eval pipeline serves, at a size that fits the free VRAM.
  3. Manual LoRA attach: low-rank A/B adapters on an attention projection,
     one forward+backward+step — grads land on A/B only, and the adapted
     forward actually moves after the step.

Everything is timed and written to smoke_result.json next to this script.
Run under the borrowed env: ~/gemma-dallas/.venv/bin/python
"""

import json
import time
from pathlib import Path

import torch

OUT = Path(__file__).resolve().parent / "smoke_result.json"
MODEL = "Qwen/Qwen3-0.6B"


def matmul_check():
    rows = {}
    for dt in (torch.float16, torch.float32, torch.bfloat16):
        name = str(dt).split(".")[-1]
        try:
            torch.manual_seed(0)
            a = torch.randn(512, 512, dtype=dt, device="cuda")
            b = torch.randn(512, 512, dtype=dt, device="cuda")
            torch.cuda.synchronize()
            t0 = time.time()
            got = (a @ b).double().cpu()
            torch.cuda.synchronize()
            ms = (time.time() - t0) * 1000
            ref = a.double().cpu() @ b.double().cpu()
            rows[name] = {
                "rel_err": float((got - ref).norm() / ref.norm()),
                "ms": round(ms, 1),
            }
            del a, b, got, ref
        except Exception as e:  # noqa: BLE001 - bf16/support failures are the measurement
            rows[name] = {"error": repr(e)[:200]}
    return rows


def generate_check(tok, model):
    ids = tok("The sum of 17 and 25 is", return_tensors="pt").to("cuda")
    torch.cuda.synchronize()
    t0 = time.time()
    out = model.generate(**ids, max_new_tokens=48, do_sample=False)
    torch.cuda.synchronize()
    dt_s = time.time() - t0
    return {
        "model": MODEL,
        "vram_mib": torch.cuda.memory_allocated() // 2**20,
        "seconds": round(dt_s, 1),
        "completion": tok.decode(out[0][ids["input_ids"].shape[1] :]),
    }


def lora_check(model):
    name, layer = next(
        (n, m) for n, m in model.named_modules() if n.endswith("self_attn.q_proj")
    )
    base = layer.weight  # (out, in), fp16 on cuda
    rank = 8
    torch.manual_seed(0)
    # both matrices random-init (not the standard B=0) so grads flow to each
    A = torch.nn.Parameter(
        torch.randn(rank, base.shape[1], device="cuda", dtype=base.dtype) * 0.01
    )
    B = torch.nn.Parameter(
        torch.randn(base.shape[0], rank, device="cuda", dtype=base.dtype) * 0.01
    )
    for p in model.parameters():
        p.requires_grad_(False)

    x = torch.randn(2, base.shape[1], device="cuda", dtype=base.dtype)
    delta0 = float(((x @ A.T) @ B.T).abs().sum())
    loss = (layer(x) + (x @ A.T) @ B.T).float().pow(2).sum()
    loss.backward()

    with torch.no_grad():
        A -= 1e-2 * A.grad
        B -= 1e-2 * B.grad
        delta1 = float(((x @ A.T) @ B.T).abs().sum())

    return {
        "target": name,
        "rank": rank,
        "A_grad_nonzero": bool(A.grad.abs().sum() > 0),
        "B_grad_nonzero": bool(B.grad.abs().sum() > 0),
        "base_grads_none": all(p.grad is None for p in model.parameters()),
        "adapter_delta_before": delta0,
        "adapter_delta_after_step": delta1,
    }


def main():
    result = {"gpu": torch.cuda.get_device_name(0), "started": time.time()}
    result["matmul"] = matmul_check()
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer

        tok = AutoTokenizer.from_pretrained(MODEL)
        model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float16).cuda()
        result["generate"] = generate_check(tok, model)
        result["lora"] = lora_check(model)
    except Exception as e:  # noqa: BLE001 - smoke must record failures, not crash
        result.setdefault("generate", {"error": repr(e)[:300]})
        result["lora"] = {"error": repr(e)[:300]}
    result["seconds_total"] = round(time.time() - result["started"], 1)
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2)[:3000])


if __name__ == "__main__":
    main()
