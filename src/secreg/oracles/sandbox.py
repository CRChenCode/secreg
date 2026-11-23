"""Hermetic execution backend for untrusted candidate code.

The local backend uses Docker with no network, a read-only root filesystem,
capability dropping, resource limits, and a writable tmpfs. There is deliberately
no host-subprocess fallback: generated code must never execute on the host.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

ORACLE_IMAGE = (
    "python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b"
)


class SandboxError(RuntimeError):
    pass


def run_sandboxed(
    code: str | dict[str, str],
    harness: str,
    backend: str = "docker",
    timeout_s: float = 10.0,
) -> dict:
    """Run candidate code plus a trusted harness and return its JSON result."""
    if backend != "docker":
        raise SandboxError(
            f"unsupported backend {backend!r}; only the verified local Docker backend is enabled"
        )

    files = {"solution.py": code} if isinstance(code, str) else dict(code)
    if "solution.py" not in files:
        raise SandboxError("repo-state input must contain solution.py")
    if any(Path(name).is_absolute() or ".." in Path(name).parts for name in files):
        raise SandboxError("candidate file paths must stay inside the isolated input directory")

    with tempfile.TemporaryDirectory(prefix="secreg-oracle-") as tmp:
        root = Path(tmp)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        (root / "harness.py").write_text(harness)

        command = [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--tmpfs",
            "/work:rw,noexec,nosuid,size=64m",
            "--memory",
            "256m",
            "--pids-limit",
            "64",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "65534:65534",
            "-e",
            "PYTHONDONTWRITEBYTECODE=1",
            "-e",
            "TMPDIR=/work",
            "-v",
            f"{root}:/input:ro",
            ORACLE_IMAGE,
            "python",
            "/input/harness.py",
        ]
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise SandboxError(f"oracle timed out after {timeout_s}s") from exc
        except FileNotFoundError as exc:
            raise SandboxError("docker executable not found") from exc

    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip()
        raise SandboxError(f"sandbox failed with exit {completed.returncode}: {message[:1000]}")
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise SandboxError(f"harness returned invalid JSON: {completed.stdout[:1000]!r}") from exc
    if not isinstance(result, dict):
        raise SandboxError("harness result must be a JSON object")
    return result
