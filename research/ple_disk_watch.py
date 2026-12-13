#!/usr/bin/env python3
"""Filesystem floor watcher for serial PLE artifact-generation runs.

Monitors the filesystem backing Docker/task caches and terminates the watched
eval process group before a large image build fills the disk. The watcher is
deliberately conservative: it never prunes Docker images, build cache, run
folders, or task data. It only logs usage and stops the eval so the owner can
choose what may be deleted.

Stdlib only; no paid API calls are ever made by this watcher.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

_SIZE_RE = re.compile(
    r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([kmgtp]?i?b)?\s*", re.IGNORECASE
)
_DECIMAL_UNITS = {
    "b": 1,
    "kb": 1_000,
    "mb": 1_000**2,
    "gb": 1_000**3,
    "tb": 1_000**4,
    "pb": 1_000**5,
}
_BINARY_UNITS = {
    "b": 1,
    "kib": 1024,
    "mib": 1024**2,
    "gib": 1024**3,
    "tib": 1024**4,
    "pib": 1024**5,
}


def parse_size_bytes(text):
  """Parses a Docker-style human size such as `45.77GB` into bytes."""
  match = _SIZE_RE.match(str(text or ""))
  if not match:
    return 0
  value = float(match.group(1))
  unit = (match.group(2) or "b").lower()
  if unit in _BINARY_UNITS:
    return int(value * _BINARY_UNITS[unit])
  return int(value * _DECIMAL_UNITS.get(unit, 1))


def parse_docker_df(text):
  """Parses `docker system df --format '{{json .}}'` output by object type."""
  rows = {}
  for line in (text or "").splitlines():
    line = line.strip()
    if not line.startswith("{"):
      continue
    try:
      row = json.loads(line)
    except ValueError:
      continue
    typ = str(row.get("Type") or "").strip().lower()
    if not typ:
      continue
    reclaim_text = str(row.get("Reclaimable") or "0B").split()[0]
    try:
      active = int(row.get("Active") or 0)
    except (TypeError, ValueError):
      active = 0
    try:
      total_count = int(row.get("TotalCount") or 0)
    except (TypeError, ValueError):
      total_count = 0
    rows[typ] = {
        "active": active,
        "total_count": total_count,
        "size_bytes": parse_size_bytes(row.get("Size")),
        "reclaimable_bytes": parse_size_bytes(reclaim_text),
    }
  return rows


def filesystem_stats(path):
  """Returns free/total bytes plus available/total inode counts for `path`."""
  st = os.statvfs(path)
  return {
      "free_bytes": st.f_bavail * st.f_frsize,
      "total_bytes": st.f_blocks * st.f_frsize,
      "free_inodes": st.f_favail,
      "total_inodes": st.f_files,
  }


def docker_df_snapshot(timeout=10):
  """Reads Docker disk usage, returning `{}` when Docker is unavailable."""
  try:
    proc = subprocess.run(
        ["docker", "system", "df", "--format", "{{json .}}"],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
  except (OSError, subprocess.SubprocessError):
    return {}
  if proc.returncode != 0:
    return {}
  return parse_docker_df(proc.stdout or "")


def docker_summary(rows):
  """Formats the Docker image/build-cache sizes relevant to PLE image builds."""
  if not rows:
    return "docker_df=unavailable"
  parts = []
  for key, label in (
      ("images", "images"),
      ("build cache", "build_cache"),
      ("containers", "containers"),
      ("local volumes", "volumes"),
  ):
    row = rows.get(key)
    if not row:
      continue
    size_gib = row["size_bytes"] / 1024**3
    reclaim_gib = row["reclaimable_bytes"] / 1024**3
    parts.append(
        f"{label}_gib={size_gib:.2f} reclaim_{label}_gib={reclaim_gib:.2f}"
    )
  return " ".join(parts) if parts else "docker_df=empty"


def _utcnow():
  return datetime.now(timezone.utc).isoformat()


def _log(path, message):
  with open(path, "a") as fh:
    fh.write(f"{_utcnow()} {message}\n")


def _terminate(pid, log):
  """Escalates SIGINT -> SIGTERM -> SIGKILL on the watched process group."""
  for sig, wait in (
      (signal.SIGINT, 15), (signal.SIGTERM, 15), (signal.SIGKILL, 0),
  ):
    try:
      os.killpg(pid, sig)
    except (ProcessLookupError, PermissionError):
      try:
        os.kill(pid, sig)
      except (ProcessLookupError, PermissionError):
        return
    _log(log, f"sent {signal.Signals(sig).name} to pgid/pid {pid}")
    if wait:
      deadline = time.monotonic() + wait
      while time.monotonic() < deadline:
        try:
          os.kill(pid, 0)
        except ProcessLookupError:
          return
        time.sleep(1)


def main(argv=None):
  parser = argparse.ArgumentParser(
      description=(
          "Terminate a PLE eval process group when filesystem free space or "
          "inode availability crosses a hard floor. Never prunes anything."
      )
  )
  parser.add_argument(
      "--pid", type=int, required=True,
      help="process/PGID to monitor and terminate on disk-floor breach",
  )
  parser.add_argument(
      "--path", default="/",
      help="filesystem path backing Docker and the eval run (default: /)",
  )
  parser.add_argument(
      "--floor-gib", type=float, required=True,
      help="minimum free binary GiB allowed before termination",
  )
  parser.add_argument(
      "--inode-floor-percent", type=float, default=0.0,
      help="minimum available-inode percentage before termination (0 disables)",
  )
  parser.add_argument(
      "--log", required=True,
      help="append-only UTC timestamped log file",
  )
  parser.add_argument("--poll-sec", type=int, default=30)
  args = parser.parse_args(argv)

  _log(
      args.log,
      f"disk watcher start pid={args.pid} path={args.path} "
      f"floor_gib={args.floor_gib} inode_floor_percent={args.inode_floor_percent}",
  )
  while True:
    try:
      os.kill(args.pid, 0)
    except ProcessLookupError:
      _log(args.log, f"watched pid {args.pid} exited — disk watcher done")
      return 0

    stats = filesystem_stats(args.path)
    free_gib = stats["free_bytes"] / 1024**3
    total_gib = stats["total_bytes"] / 1024**3
    inode_percent = (
        100.0 * stats["free_inodes"] / stats["total_inodes"]
        if stats["total_inodes"]
        else 100.0
    )
    docker_rows = docker_df_snapshot()
    breach = []
    if free_gib < args.floor_gib:
      breach.append(f"free_gib {free_gib:.2f} < floor {args.floor_gib:.2f}")
    if args.inode_floor_percent > 0 and inode_percent < args.inode_floor_percent:
      breach.append(
          f"inode_free_percent {inode_percent:.2f} < floor "
          f"{args.inode_floor_percent:.2f}"
      )
    _log(
        args.log,
        f"free_gib={free_gib:.2f}/{total_gib:.2f} "
        f"inode_free_percent={inode_percent:.2f} "
        f"{docker_summary(docker_rows)} breach={'yes' if breach else 'no'}",
    )
    if breach:
      _log(
          args.log,
          "disk floor reached: " + "; ".join(breach)
          + f" — terminating pid {args.pid}; no Docker data was pruned",
      )
      _terminate(args.pid, args.log)
      return 2
    time.sleep(args.poll_sec)


if __name__ == "__main__":
  sys.exit(main())
