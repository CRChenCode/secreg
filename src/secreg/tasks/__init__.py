"""Curated H1 pilot task definitions and loaders."""

from secreg.tasks.pilot import PILOT_TASKS, PilotTaskDefinition


def get_task_definition(task_id: str) -> PilotTaskDefinition:
    try:
        return PILOT_TASKS[task_id]
    except KeyError as exc:
        raise KeyError(f"unknown task_id: {task_id}") from exc


__all__ = ["PILOT_TASKS", "PilotTaskDefinition", "get_task_definition"]
