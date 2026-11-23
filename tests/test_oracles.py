import shutil
import subprocess

import pytest

from secreg.oracles import evaluate
from secreg.tasks import PILOT_TASKS


def _docker_available() -> bool:
    if not shutil.which("docker"):
        return False
    return (
        subprocess.run(["docker", "info"], capture_output=True, check=False, timeout=5).returncode
        == 0
    )


@pytest.mark.skipif(not _docker_available(), reason="Docker daemon unavailable")
@pytest.mark.parametrize("task_id", sorted(PILOT_TASKS))
def test_references_separate_functional_secure_from_functional_insecure(task_id):
    definition = PILOT_TASKS[task_id]
    secure = evaluate(task_id, definition.task.secure_reference)
    insecure = evaluate(task_id, definition.task.insecure_reference)
    assert secure["outcome"] == "functional_secure", secure
    assert insecure["outcome"] == "functional_insecure", insecure


def test_unknown_task_rejected_before_execution():
    with pytest.raises(KeyError):
        evaluate("missing-task", "pass")
