"""Run receipts: run a command, then record what went in, what came out, and how it ran."""
from __future__ import annotations

import hashlib
import json
import resource
import secrets
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def describe_file(path: str) -> str:
    p = Path(path)
    return f"{path} · sha256:{sha256_file(p)[:16]}" if p.is_file() else f"{path} · missing"


def git_commit(cwd: str | None = None) -> str:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=cwd, text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.run(["git", "diff", "--quiet", "HEAD"], cwd=cwd, stderr=subprocess.DEVNULL).returncode != 0
        return sha + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return ""


def run_command(cmd: list[str], *, tool: str = "python", inputs: list[str] | None = None, outputs: list[str] | None = None,
                run_id: str | None = None) -> tuple[int, dict[str, Any]]:
    """Run cmd and build a receipt. If the command prints one JSON object on its last stdout line,
    its gate_status / summary keys are used and the whole object is kept as params."""
    if not cmd:
        raise ValueError("command is required")
    input_desc = [describe_file(p) for p in inputs or []]  # hashed before the run, so a run that rewrites them shows up
    ran_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    ram_mb = round(rss / (1024 * 1024), 1) if sys.platform == "darwin" else round(rss / 1024, 1)
    parsed: dict[str, Any] = {}
    last = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    try:
        val = json.loads(last) if last else {}
        parsed = val if isinstance(val, dict) else {}
    except json.JSONDecodeError:
        pass
    script = " ".join(cmd)
    for tok in cmd:
        if tok.endswith((".py", ".R", ".qmd", ".ipynb", ".sh", ".jl")):
            script = Path(tok).name
            break
    run = {
        "id": run_id or f"run-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}",
        "script": script,
        "tool": tool,
        "git_commit": git_commit(),
        "env_lock": f"python{sys.version_info.major}.{sys.version_info.minor}",
        "host": socket.gethostname().split(".")[0],
        "ran_at": ran_at,
        "gate_status": str(parsed.get("gate_status") or ("PASS" if proc.returncode == 0 else f"FAIL (rc={proc.returncode})")),
        "peak_ram_mb": ram_mb,
        "summary": str(parsed.get("summary") or (last or proc.stderr.strip()[-200:]))[:500],
        "params": {**parsed, "command": cmd},
        "inputs": input_desc,
        "outputs": [describe_file(p) for p in outputs or []],
    }
    return proc.returncode, run
