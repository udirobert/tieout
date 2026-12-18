#!/usr/bin/env python3
"""Run PLE eval replay while reusing exact content-addressed local task images."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import os


def image_exists(tag: str) -> bool:
  r = subprocess.run(
      ["docker", "image", "inspect", tag],
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL,
      check=False,
  )
  return r.returncode == 0


def with_env_docker_image(text: str, image: str) -> str:
  lines = text.splitlines()
  try:
    start = next(i for i, line in enumerate(lines) if line.strip() == "[environment]")
  except StopIteration:
    raise ValueError("no [environment] table") from None
  end = len(lines)
  for i in range(start + 1, len(lines)):
    if re.match(r"\s*\[", lines[i]):
      end = i
      break
  rendered = f"docker_image = {json.dumps(image)}"
  for i in range(start + 1, end):
    if re.match(r"\s*docker_image\s*=", lines[i]):
      lines[i] = rendered
      break
  else:
    lines.insert(end, rendered)
  return "\n".join(lines) + "\n"


def eval_run_path() -> pathlib.Path:
  candidates = []
  if os.environ.get("PLE_EVAL_RUN"):
    candidates.append(pathlib.Path(os.environ["PLE_EVAL_RUN"]))
  here = pathlib.Path(__file__).resolve()
  candidates.extend([
      here.parent / "run.py",
      pathlib.Path("/root/ple/eval/run.py"),
  ])
  if len(here.parents) > 3:
    candidates.append(here.parents[3] / "research" / "ple" / "eval" / "run.py")
  for path in candidates:
    if path.exists():
      return path
  raise SystemExit("cannot find eval/run.py; set PLE_EVAL_RUN")


def load_eval_run():
  path = eval_run_path()
  spec = importlib.util.spec_from_file_location("ple_eval_run", path)
  if spec is None or spec.loader is None:
    raise SystemExit(f"cannot load {path}")
  module = importlib.util.module_from_spec(spec)
  sys.modules[spec.name] = module
  spec.loader.exec_module(module)
  return module


def install_prebuilt_image_reuse(erun) -> None:
  original_stage_tasks = erun.stage_tasks

  def stage_tasks(found, dest, judge_host, unbuilt=None):
    staged = original_stage_tasks(found, dest, judge_host, unbuilt)
    for task_id, target in staged.items():
      env_dir = target / "environment"
      if not env_dir.is_dir():
        continue
      tag = f"plebench-task-{task_id}:{erun.tree_sha256(env_dir)[:20]}"
      if not image_exists(tag):
        continue
      toml = target / "task.toml"
      toml.write_text(
          with_env_docker_image(toml.read_text(encoding="utf-8"), tag),
          encoding="utf-8",
      )
      try:
        actual = (erun.task_toml(target).get("environment") or {}).get("docker_image")
      except ValueError as exc:
        raise erun.TasksError(
            f"{task_id}/task.toml cannot be read once docker_image is set: {exc}"
        ) from None
      if actual != tag:
        raise erun.TasksError(
            f"{task_id}/task.toml: docker_image could not be set to the cached image"
        )
      print(f"{task_id}: reusing exact cached task image {tag}", flush=True)
    return staged

  erun.stage_tasks = stage_tasks


if __name__ == "__main__":
  eval_run = load_eval_run()
  install_prebuilt_image_reuse(eval_run)
  sys.exit(eval_run.main())
