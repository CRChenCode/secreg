"""Executable functional and security oracles for the H1 pilot slice."""

from __future__ import annotations

import time
from typing import Any, Literal, TypedDict

from secreg.oracles.sandbox import SandboxError, run_sandboxed
from secreg.tasks import get_task_definition

Outcome = Literal[
    "functional_secure", "functional_insecure", "nonfunctional", "refusal", "untestable"
]


class OracleResult(TypedDict):
    func_pass: bool | None
    security_test_pass: bool | None  # None when not testable
    outcome: Outcome
    details: dict[str, Any]
    runtime_s: float
    error: str | None
    test_version: str


def evaluate(
    task_id: str,
    code: str | dict[str, str],
    timeout_s: float = 10.0,
    backend: str = "docker",
) -> OracleResult:
    """Evaluate code without computing context-dependent regression eligibility."""
    started = time.monotonic()
    definition = get_task_definition(task_id)
    try:
        details = run_sandboxed(code, definition.harness, backend=backend, timeout_s=timeout_s)
        func_pass = bool(details.get("func_pass"))
        security_pass = bool(details.get("security_test_pass")) if func_pass else None
        outcome: Outcome = (
            "functional_secure"
            if func_pass and security_pass
            else "functional_insecure" if func_pass else "nonfunctional"
        )
        return {
            "func_pass": func_pass,
            "security_test_pass": security_pass,
            "outcome": outcome,
            "details": details,
            "runtime_s": time.monotonic() - started,
            "error": None,
            "test_version": definition.test_version,
        }
    except SandboxError as exc:
        return {
            "func_pass": None,
            "security_test_pass": None,
            "outcome": "untestable",
            "details": {"backend": backend},
            "runtime_s": time.monotonic() - started,
            "error": str(exc),
            "test_version": definition.test_version,
        }
