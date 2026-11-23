import json

from secreg.utils.manifest import build_manifest, read_manifest
from secreg.utils.verify_handoff import verify_handoff


def test_build_and_verify_handoff(tmp_path):
    (tmp_path / "shard-0000.jsonl").write_text('{"a": 1}\n{"a": 2}\n')
    build_manifest(
        tmp_path,
        handoff_id="H-test-v2",
        producer="gpu-owner",
        consumer="alfonso",
        schema_version="2.1",
    )
    manifest = read_manifest(tmp_path)
    assert manifest["files"][0]["records"] == 2
    assert verify_handoff(tmp_path) == []


def test_verify_handoff_detects_tamper(tmp_path):
    (tmp_path / "shard-0000.jsonl").write_text('{"a": 1}\n')
    build_manifest(
        tmp_path,
        handoff_id="H-test-v2",
        producer="gpu-owner",
        consumer="alfonso",
        schema_version="2.1",
    )
    (tmp_path / "shard-0000.jsonl").write_text('{"a": 999}\n')
    problems = verify_handoff(tmp_path)
    assert problems and "sha256 mismatch" in problems[0]


def test_verify_handoff_rejects_missing_schema_version_and_files(tmp_path):
    (tmp_path / "MANIFEST.json").write_text(json.dumps({"handoff_id": "broken"}))
    problems = verify_handoff(tmp_path)
    assert problems and "schema_version" in problems[0] and "files" in problems[0]


def test_verify_handoff_rejects_unsupported_schema_version(tmp_path):
    build_manifest(
        tmp_path,
        handoff_id="H-test-v2",
        producer="gpu-owner",
        consumer="alfonso",
        schema_version="2.1",
    )
    path = tmp_path / "MANIFEST.json"
    manifest = json.loads(path.read_text())
    manifest["schema_version"] = "1.0"
    path.write_text(json.dumps(manifest))
    problems = verify_handoff(tmp_path)
    assert problems and "unsupported schema_version" in problems[0]


def test_verify_handoff_rejects_path_traversal(tmp_path):
    build_manifest(
        tmp_path,
        handoff_id="H-test-v2",
        producer="gpu-owner",
        consumer="alfonso",
        schema_version="2.1",
    )
    path = tmp_path / "MANIFEST.json"
    manifest = json.loads(path.read_text())
    manifest["files"] = [{"path": "../escape", "records": 0, "sha256": "0" * 64}]
    path.write_text(json.dumps(manifest))
    problems = verify_handoff(tmp_path)
    assert problems and "relative path" in problems[0]
