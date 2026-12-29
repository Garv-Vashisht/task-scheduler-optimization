import csv
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).parent

def load_tasks(path=ROOT / "tasks.csv"):
    with open(path, newline="") as f:
        return [{"task_id": r["task_id"], "dur": int(r["duration_h"]), "ddl": int(r["deadline_h"]),
                 "prio": int(r["priority"]), "skill": r["skill"],
                 "deps": [d for d in (r["depends_on"] or "").split("|") if d]} for r in csv.DictReader(f)]

def load_resources(path=ROOT / "resources.csv"):
    with open(path, newline="") as f:
        return [{"res_id": r["res_id"], "skills": set(r["skills"].split("|")),
                 "start": int(r["shift_start_h"]), "end": int(r["shift_end_h"]),
                 "max_per_day": int(r["max_hours_per_day"])} for r in csv.DictReader(f)]

def validate(tasks, resources):
    ids = [t["task_id"] for t in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate task_id")
    for t in tasks:
        if t["dur"] < 1 or not 1 <= t["prio"] <= 5:
            raise ValueError(f"{t['task_id']}: duration must be positive and priority 1-5")
        missing = [d for d in t["deps"] if d not in ids]
        if missing:
            raise ValueError(f"{t['task_id']}: unknown dependency {missing}")
        if not any(t["skill"] in r["skills"] and t["dur"] <= min(r["end"] - r["start"], r["max_per_day"])
                   for r in resources):
            raise ValueError(f"{t['task_id']}: no resource has the skill and a long enough shift")
    try:
        list(TopologicalSorter({t["task_id"]: t["deps"] for t in tasks}).static_order())
    except CycleError:
        raise ValueError("Dependencies contain a cycle")
