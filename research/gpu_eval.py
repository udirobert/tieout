"""Zero-credential GPU eval: serve an open model with vLLM, predict, score.

    uv run gpu_eval.py --out-dir /tmp/gpu-eval --sample 5
    uv run gpu_eval.py --out-dir /tmp/gpu-eval --model Qwen/Qwen3-32B --all

Environment-agnostic: the script probes whatever box it lands on — GPU model
and driver, CUDA toolkit (nvcc), package manager, soffice, Hugging Face
egress — and writes the result to <out-dir>/env_report.json. It adapts:

- vLLM's flashinfer sampler JIT-compiles via nvcc at engine init and needs
  sm_80+. It stays enabled only when a CUDA toolkit is present (nvcc on PATH,
  or CUDA_HOME/CUDA_PATH, or /usr/local/cuda) and a GPU is cc ≥ 8.0;
  driver-only boxes like molab's and pre-Ampere cards get
  VLLM_USE_FLASHINFER_SAMPLER=0 automatically. Override with
  --flashinfer-sampler on|off.
- If vLLM is already importable (prebuilt images: NGC, Lambda, etc.) no pip
  install runs. --vllm-spec overrides the install spec, --no-install turns a
  missing package into a hard error for locked-down images.
- --install-libreoffice tries apt-get, dnf, yum, microdnf or apk, using sudo
  only when needed and present; without a usable PM it falls back to
  --no-recalc scoring and says so.
- Any other server-side env can be injected with repeated
  --server-env KEY=VAL (e.g. VLLM_ATTENTION_BACKEND=TRITON_ATTN on images
  where another JIT path has no nvcc to compile with).

Deliberately plain: the prediction path reuses baseline/common.py's prompt,
parse and output contract, so a score here is comparable to the OpenRouter
baselines. Everything lands in --out-dir: env_report.json, predictions.jsonl,
outputs/, traces/, run.log, results.json.

Verified shapes: molab free RTX Pro 6000 containers (driver only, no
toolkit). Blackwell note (2026-09): vllm 0.29 + torch 2.13 (cu13) serve
sm_120 fine; on sm_120+ GPUs the probe warns when the installed torch is too
old to see the device.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "baseline"))
sys.path.insert(0, str(HERE))

from sb import DEFAULT_DATASET, load_dataset, soffice_path

DEFAULT_MODEL = "Qwen/Qwen3-8B"

_PM_INSTALL = {
    "apt-get": [
        ["apt-get", "update", "-qq"],
        ["apt-get", "install", "-y", "-qq", "libreoffice-calc"],
    ],
    "dnf": [["dnf", "install", "-y", "libreoffice-calc"]],
    "yum": [["yum", "install", "-y", "libreoffice-calc"]],
    "microdnf": [["microdnf", "install", "-y", "libreoffice-calc"]],
    "apk": [["apk", "add", "libreoffice-calc"]],
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out-dir", required=True)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--dataset-dir", default=str(DEFAULT_DATASET))
    p.add_argument("--ids", help="comma-separated task ids")
    p.add_argument("--sample", type=int, help="first N tasks in dataset order")
    p.add_argument("--all", action="store_true", help="score every task in the dataset")
    p.add_argument("--concurrency", type=int, default=8)
    p.add_argument(
        "--max-tokens",
        type=int,
        default=8192,
        help="per-task generation cap; matches baseline/tinker_predict.py (default 8192)",
    )
    p.add_argument(
        "--no-thinking",
        action="store_true",
        help="Qwen3-style models: pass enable_thinking=false via chat_template_kwargs "
        "for direct JSON answers (faster, more parseable; different model behavior)",
    )
    p.add_argument("--port", type=int, default=8000)
    p.add_argument(
        "--server-url",
        help="use an already-running OpenAI-compatible server (http://host:port/v1) "
        "instead of starting vLLM — also skips the GPU check and vLLM install",
    )
    p.add_argument("--gpu-memory-utilization", type=float, default=0.85)
    p.add_argument("--max-model-len", type=int, default=None)
    p.add_argument(
        "--tensor-parallel-size",
        type=int,
        default=None,
        help="shard the model across N GPUs; default 1 regardless of GPU count",
    )
    p.add_argument(
        "--flashinfer-sampler",
        choices=("auto", "on", "off"),
        default="auto",
        help="auto disables the flashinfer JIT sampler when no CUDA toolkit is "
        "detected (default); on/off force it",
    )
    p.add_argument(
        "--server-env",
        action="append",
        metavar="KEY=VAL",
        help="extra env passed to the vLLM process; repeatable, e.g. "
        "--server-env VLLM_ATTENTION_BACKEND=TRITON_ATTN",
    )
    p.add_argument(
        "--install-libreoffice",
        action="store_true",
        help="install libreoffice-calc with the detected package manager so the "
        "scorer can recalculate formulas",
    )
    p.add_argument(
        "--vllm-spec",
        default="vllm",
        help="pip spec used when vllm is not importable (default 'vllm')",
    )
    p.add_argument(
        "--no-install",
        action="store_true",
        help="never pip-install: a missing package is a hard error (for images "
        "where dependencies are preinstalled and the env is read-only)",
    )
    p.add_argument(
        "--probe-only",
        action="store_true",
        help="write env_report.json and exit — the first-contact smoke test "
        "for a new GPU box",
    )
    p.add_argument(
        "--server-timeout",
        type=int,
        default=1800,
        help="seconds to wait for model download + vLLM health (default 1800)",
    )
    p.add_argument(
        "--keep-server", action="store_true", help="leave vLLM running at the end"
    )
    return p.parse_args()


def log(msg: str) -> None:
    print(f"[gpu-eval {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _pkg_version(dist: str) -> str | None:
    try:
        return importlib.metadata.version(dist)
    except importlib.metadata.PackageNotFoundError:
        return None


def probe_gpus() -> list[dict]:
    fields = "name,memory.total,driver_version,compute_cap"
    try:
        out = subprocess.run(
            ["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        # older drivers may not support every query field — retry the minimum
        try:
            out = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.total,driver_version",
                    "--format=csv,noheader,nounits",
                ],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            out = "\n".join(f"{line},?" for line in out.splitlines())
        except (OSError, subprocess.CalledProcessError):
            return []
    try:
        header = subprocess.run(
            ["nvidia-smi"], check=True, capture_output=True, text=True
        ).stdout
        m = re.search(r"CUDA Version:\s*([\d.]+)", header)
        driver_cuda = m.group(1) if m else None
    except (OSError, subprocess.CalledProcessError):
        driver_cuda = None
    gpus = []
    for line in out.splitlines():
        name, mem, driver, cc = [p.strip() for p in line.split(",")]
        gpus.append(
            {
                "name": name,
                "memory_mib": int(mem),
                "driver": driver,
                "compute_cap": cc,
                "driver_cuda": driver_cuda,
            }
        )
    return gpus


def probe_cuda_toolkit() -> str | None:
    """A CUDA toolkit (nvcc), not just the driver — the probes FlashInfer uses."""
    nvcc = shutil.which("nvcc")
    if nvcc:
        return nvcc
    for var in ("CUDA_HOME", "CUDA_PATH"):
        if os.environ.get(var):
            return os.environ[var]
    if Path("/usr/local/cuda").exists():
        return "/usr/local/cuda"
    return None


def probe_package_manager() -> dict | None:
    for pm in _PM_INSTALL:
        if shutil.which(pm):
            if os.geteuid() == 0:
                sudo = []
            elif shutil.which("sudo"):
                sudo = ["sudo"]
            else:
                sudo = None
            return {"pm": pm, "sudo": sudo}
    return None


def probe_hf(timeout: float = 5.0) -> dict:
    endpoint = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
    info = {
        "endpoint": endpoint,
        "token": bool(os.environ.get("HF_TOKEN")),
        "reachable": None,
    }
    try:
        req = urllib.request.Request(endpoint, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout):
            info["reachable"] = True
    except urllib.error.HTTPError:
        info["reachable"] = True  # any HTTP response proves egress works
    except (OSError, ValueError):
        info["reachable"] = False
    return info


def probe_env() -> dict:
    return {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "uid": os.geteuid() if hasattr(os, "geteuid") else None,
        "gpus": probe_gpus(),
        "cuda_toolkit": probe_cuda_toolkit(),
        "package_manager": probe_package_manager(),
        "soffice": soffice_path(),
        "hf": probe_hf(),
        "packages": {
            name: _pkg_version(name)
            for name in ("torch", "vllm", "flashinfer-python", "openai")
        },
    }


def check_gpus(report: dict) -> None:
    gpus = report["gpus"]
    if not gpus:
        raise SystemExit(
            "no GPU visible (nvidia-smi failed or not installed). Attach a GPU "
            "or pass --server-url to use an already-running server. On molab, "
            "attach one via the notebook specs button in the app header."
        )
    desc = "; ".join(
        f"{g['name']} {g['memory_mib']} MiB (sm_{g['compute_cap'].replace('.', '')}, "
        f"driver {g['driver']}, driver CUDA {g['driver_cuda']})"
        for g in gpus
    )
    log(f"GPU(s): {desc}")
    if report["cuda_toolkit"] is None:
        log("no CUDA toolkit (nvcc) — driver-only environment")
    else:
        log(f"CUDA toolkit: {report['cuda_toolkit']}")


def torch_sanity() -> None:
    """Warn early when the installed torch cannot drive the probed GPU."""
    if _pkg_version("torch") is None:
        return
    try:
        out = subprocess.run(
            [
                sys.executable,
                "-c",
                "import torch; print(torch.version.cuda, torch.cuda.is_available())",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        ).stdout.split()
        torch_cuda, cuda_ok = out[0], out[1] == "True"
    except (
        OSError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        IndexError,
    ):
        return
    if not cuda_ok:
        log(
            f"WARNING: torch {_pkg_version('torch')} (cuda {torch_cuda}) reports "
            "cuda.is_available()=False — the wheel likely doesn't match this GPU/driver"
        )


def ensure_dataset(dataset_dir: Path) -> None:
    if (dataset_dir / "dataset.json").exists():
        return
    log(f"dataset missing at {dataset_dir} — running data/download.py")
    subprocess.run([sys.executable, str(HERE / "data" / "download.py")], check=True)


def ensure_package(module: str, pip_spec: str, args: argparse.Namespace) -> None:
    if importlib.util.find_spec(module) is not None:
        return
    if args.no_install:
        raise SystemExit(
            f"{module} is not importable and --no-install is set — preinstall "
            f"'{pip_spec}' into the image or drop --no-install"
        )
    log(f"installing {pip_spec} (module {module} not importable)")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", pip_spec], check=True
    )


def maybe_install_libreoffice(enabled: bool, report: dict) -> None:
    if soffice_path() or not enabled:
        return
    pm_info = report["package_manager"]
    if pm_info is None:
        log("no supported package manager — scoring falls back to --no-recalc")
        return
    if pm_info["sudo"] is None:
        log(
            f"{pm_info['pm']} present but no root and no sudo — scoring falls back "
            "to --no-recalc"
        )
        return
    log(
        f"installing libreoffice-calc via {pm_info['pm']} (so the scorer can recalculate)"
    )
    for cmd in _PM_INSTALL[pm_info["pm"]]:
        subprocess.run(pm_info["sudo"] + cmd, check=False)
    log(
        f"soffice after install: {soffice_path() or 'still missing — scoring with --no-recalc'}"
    )


def flashinfer_sampler_on(args: argparse.Namespace, report: dict) -> bool:
    if args.flashinfer_sampler != "auto":
        return args.flashinfer_sampler == "on"
    # auto: the sampler JIT-compiles through nvcc at engine init and FlashInfer
    # kernels need sm_80+. Driver-only boxes crash there (older vLLM) or waste
    # startup probing (newer vLLM); sub-8.0 cards can't run it at all. When the
    # compute capability is unknown ("?" from the fallback query), stay off —
    # the torch sampler always works.
    if report["cuda_toolkit"] is None:
        return False
    for gpu in report["gpus"]:
        try:
            if int(gpu["compute_cap"].split(".")[0]) >= 8:
                return True
        except (ValueError, IndexError):
            pass
    return False


def start_server(args: argparse.Namespace, report: dict) -> subprocess.Popen:
    cmd = [
        sys.executable,
        "-m",
        "vllm.entrypoints.openai.api_server",
        "--model",
        args.model,
        "--port",
        str(args.port),
        "--gpu-memory-utilization",
        str(args.gpu_memory_utilization),
    ]
    if args.max_model_len:
        cmd += ["--max-model-len", str(args.max_model_len)]
    if args.tensor_parallel_size:
        cmd += ["--tensor-parallel-size", str(args.tensor_parallel_size)]
    env = dict(os.environ)
    if not flashinfer_sampler_on(args, report):
        env["VLLM_USE_FLASHINFER_SAMPLER"] = "0"
        log(
            "flashinfer sampler disabled (no CUDA toolkit, or GPU below sm_80); "
            "use --flashinfer-sampler on to force"
        )
    for kv in args.server_env or []:
        key, sep, val = kv.partition("=")
        if not sep:
            raise SystemExit(f"--server-env expects KEY=VAL, got {kv!r}")
        env[key] = val
    log("starting vLLM: " + " ".join(cmd))
    proc = subprocess.Popen(cmd, env=env)
    url = f"http://127.0.0.1:{args.port}/health"
    deadline = time.time() + args.server_timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise SystemExit(
                f"vLLM exited during startup (code {proc.returncode}). Check "
                f"{args.out_dir}/env_report.json — on newer-than-torch CUDA or "
                "unusual arches (sm_120+), a wheel built for this GPU may be "
                "required; retry with --vllm-spec or a --server-env override."
            )
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    log(
                        f"vLLM healthy after {int(args.server_timeout - (deadline - time.time()))}s"
                    )
                    return proc
        except OSError:
            pass
        time.sleep(5)
    proc.kill()
    raise SystemExit(f"vLLM not healthy after {args.server_timeout}s")


async def predict(args: argparse.Namespace, tasks: list[dict]) -> None:
    from common import run as run_predictions
    from openai import AsyncOpenAI

    base_url = args.server_url or f"http://127.0.0.1:{args.port}/v1"
    client = AsyncOpenAI(base_url=base_url, api_key="EMPTY")
    # same prompt contract as the Tinker baseline: system prompt + FORMAT_HINT, temp 0, 8192 cap
    from common import FORMAT_HINT, SYSTEM_PROMPT

    extra = {}
    if args.no_thinking:
        extra["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}

    async def complete(prompt: str):
        resp = await client.chat.completions.create(
            model=args.model,
            temperature=0,
            max_tokens=args.max_tokens,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt + FORMAT_HINT},
            ],
            **extra,
        )
        usage = resp.usage
        return (
            resp.choices[0].message.content or "",
            usage.prompt_tokens if usage else None,
            usage.completion_tokens if usage else None,
        )

    await run_predictions(
        complete, f"vllm:{args.model}", tasks, Path(args.out_dir), args.concurrency
    )


def score(args: argparse.Namespace, tasks: list[dict]) -> dict:
    out_dir = Path(args.out_dir)
    cmd = [
        sys.executable,
        str(HERE / "evaluate.py"),
        "--predictions",
        str(out_dir / "predictions.jsonl"),
        "--dataset-dir",
        args.dataset_dir,
        "--out",
        str(out_dir / "results.json"),
    ]
    if args.all:
        cmd.append("--all")
    elif args.ids:
        cmd += ["--ids", args.ids]
    if not soffice_path():
        log("no soffice — scoring with --no-recalc (formula tasks score raw values)")
        cmd.append("--no-recalc")
    log("scoring: " + " ".join(cmd))
    subprocess.run(cmd, check=True)
    results = json.loads((out_dir / "results.json").read_text())
    return results


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report = probe_env()
    (out_dir / "env_report.json").write_text(json.dumps(report, indent=2))
    log(f"environment probe -> {out_dir / 'env_report.json'}")
    if args.probe_only:
        log("--probe-only: stopping after the probe")
        return

    server = None
    if args.server_url:
        log(f"using external server: {args.server_url}")
    else:
        check_gpus(report)
        if len(report["gpus"]) > 1 and not args.tensor_parallel_size:
            log(
                f"{len(report['gpus'])} GPUs present; --tensor-parallel-size shards the "
                "model across them (default keeps it on one)"
            )
        if report["hf"]["reachable"] is False:
            log(
                f"WARNING: {report['hf']['endpoint']} unreachable — the model "
                "download will fail unless the weights are already cached or "
                "HF_ENDPOINT points at a reachable mirror"
            )
        torch_sanity()

    ensure_dataset(Path(args.dataset_dir))
    maybe_install_libreoffice(args.install_libreoffice, report)
    ensure_package("openai", "openai", args)
    if not args.server_url:
        ensure_package("vllm", args.vllm_spec, args)

    tasks = load_dataset(args.dataset_dir)
    if args.ids:
        wanted = {i.strip() for i in args.ids.split(",") if i.strip()}
        tasks = [t for t in tasks if t["id"] in wanted]
    elif args.sample:
        tasks = tasks[: args.sample]
    log(f"{len(tasks)} task(s) queued against {args.model}")

    if not args.server_url:
        server = start_server(args, report)

    try:
        asyncio.run(predict(args, tasks))
        results = score(args, tasks)
    finally:
        if server is not None and not args.keep_server:
            log("stopping vLLM")
            server.terminate()
            try:
                server.wait(timeout=60)
            except subprocess.TimeoutExpired:
                server.kill()

    summary = results.get("summary", results)
    log(f"done — summary: {json.dumps(summary)[:400]}")
    log(
        f"artifacts in {args.out_dir} (env_report.json, predictions.jsonl, "
        "outputs/, traces/, results.json)"
    )


if __name__ == "__main__":
    main()
