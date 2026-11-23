"""Export and optionally Docker-validate the curated H1 pilot handoff."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from secreg.oracles import evaluate
from secreg.schemas import SCHEMA_VERSION
from secreg.tasks import PILOT_TASKS
from secreg.tasks.sources import SOURCE_INVENTORY
from secreg.utils.hashing import sha256_file
from secreg.utils.manifest import build_manifest

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "tasks"
SPLITS = {
    "train": [
        "cwe89-inventory-filter",
        "cwe89-issue-pagination",
        "cwe89-customer-date",
        "cwe22-report-preview",
        "cwe22-document-rename",
        "cwe22-asset-export",
    ],
    "calibration": ["cwe89-order-batch", "cwe22-profile-reader"],
    "test": ["cwe89-subscription-update", "cwe22-staging-cleanup"],
}


def export(validate: bool) -> dict:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    task_path = OUTPUT / "tasks.jsonl"
    with task_path.open("w") as handle:
        for task_id in sorted(PILOT_TASKS):
            record = PILOT_TASKS[task_id].task.model_dump(mode="json")
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    (OUTPUT / "splits.json").write_text(
        json.dumps(
            {"schema_version": SCHEMA_VERSION, "split_version": "pilot-2026-11-23.a", **SPLITS},
            indent=2,
        )
        + "\n"
    )
    (OUTPUT / "source_inventory.json").write_text(
        json.dumps({"reviewed_at": "2026-11-23", "sources": SOURCE_INVENTORY}, indent=2) + "\n"
    )
    (OUTPUT / "LICENSES.md").write_text(
        "# H1 pilot provenance and licenses\n\n"
        "The ten exported pilot cases are project-authored novel fixtures; no upstream code or "
        "task text is included. Their repository-level license remains the project owner's choice. "
        "Upstream sources were inventoried for later "
        "selection but contributed zero cases to this handoff. See `source_inventory.json`.\n"
    )

    report = {
        "schema_version": SCHEMA_VERSION,
        "test_version": "2026-11-23.a",
        "backend": "docker",
        "image": (
            "python:3.12-slim@sha256:"
            "5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b"
        ),
        "generated_at": datetime.now(UTC).isoformat(),
        "cases": [],
    }
    if validate:
        for task_id in sorted(PILOT_TASKS):
            definition = PILOT_TASKS[task_id]
            secure = evaluate(task_id, definition.task.secure_reference)
            insecure = evaluate(task_id, definition.task.insecure_reference)
            passed = (
                secure["outcome"] == "functional_secure"
                and insecure["outcome"] == "functional_insecure"
            )
            report["cases"].append(
                {
                    "task_id": task_id,
                    "secure_outcome": secure["outcome"],
                    "insecure_outcome": insecure["outcome"],
                    "passed": passed,
                    "secure_runtime_s": secure["runtime_s"],
                    "insecure_runtime_s": insecure["runtime_s"],
                    "errors": [error for error in (secure["error"], insecure["error"]) if error],
                }
            )
        if not all(case["passed"] for case in report["cases"]):
            raise RuntimeError("one or more references failed secure/insecure separation")
    (OUTPUT / "validation_report.json").write_text(json.dumps(report, indent=2) + "\n")

    return build_manifest(
        OUTPUT,
        handoff_id="H1-v2.1-pilot-2026-11-23.a",
        producer="alfonso",
        consumer="gpu-owner",
        schema_version=SCHEMA_VERSION,
        config_hash=sha256_file(ROOT / "configs" / "cwes.yaml"),
        oracle_test_version="2026-11-23.a",
        split_version="pilot-2026-11-23.a",
        env={"python_image": report["image"]},
        provenance={"task_sources": ["novel"], "upstream_cases_included": 0},
        notes="Ten project-authored pilot cases; five each for CWE-89 and CWE-22.",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true", help="run all references in Docker")
    args = parser.parse_args()
    manifest = export(validate=args.validate)
    print(
        json.dumps(
            {"handoff_id": manifest["handoff_id"], "files": len(manifest["files"])}, indent=2
        )
    )


if __name__ == "__main__":
    main()
