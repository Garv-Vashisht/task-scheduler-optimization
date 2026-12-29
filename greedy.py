"""Priority-first list scheduling. Priority 5 is the most important."""
from data import validate

def greedy_schedule(tasks, resources, horizon=96):
    validate(tasks, resources)
    pending = {t["task_id"]: t for t in tasks}
    busy = {r["res_id"]: set() for r in resources}
    ends, plan = {}, []
    while pending:
        ready = [t for t in pending.values() if all(d in ends for d in t["deps"])]
        t = min(ready, key=lambda x: (-x["prio"], x["ddl"], x["task_id"]))
        earliest = max((ends[d] for d in t["deps"]), default=0)
        best = None
        for r in resources:
            if t["skill"] not in r["skills"]:
                continue
            for s in range(earliest, horizon - t["dur"] + 1):
                day, hour = divmod(s, 24)
                hours = set(range(s, s + t["dur"]))
                used = sum(h // 24 == day for h in busy[r["res_id"]])
                if (r["start"] <= hour and hour + t["dur"] <= r["end"] and not hours & busy[r["res_id"]]
                        and used + t["dur"] <= r["max_per_day"]):
                    if best is None or s < best[0]:
                        best = (s, r["res_id"])
                    break
        if best is None:
            raise ValueError(f"Greedy found no slot for {t['task_id']} within {horizon} h")
        s, rid = best
        busy[rid] |= set(range(s, s + t["dur"]))
        ends[t["task_id"]] = s + t["dur"]
        plan.append({"task_id": t["task_id"], "res_id": rid, "start": s, "end": s + t["dur"]})
        del pending[t["task_id"]]
    return plan
