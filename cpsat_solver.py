from ortools.sat.python import cp_model
from data import validate

def solve_cpsat(tasks, resources, horizon=96, objective="lateness", time_limit=10.0):
    validate(tasks, resources)
    m = cp_model.CpModel()
    days = (horizon + 23) // 24
    start, end, choice, load, per_res = {}, {}, {}, {}, {r["res_id"]: [] for r in resources}
    for t in tasks:
        i, dur = t["task_id"], t["dur"]
        start[i] = m.new_int_var(0, horizon, f"s_{i}")
        end[i] = m.new_int_var(0, horizon, f"e_{i}")
        m.add(end[i] == start[i] + dur)
        options = []
        for r in resources:
            if t["skill"] not in r["skills"] or dur > min(r["end"] - r["start"], r["max_per_day"]):
                continue
            for d in range(days):           # one boolean per (task, resource, day)
                lo, hi = d * 24 + r["start"], min(d * 24 + r["end"], horizon) - dur
                if hi < lo:
                    continue
                x = m.new_bool_var(f"x_{i}_{r['res_id']}_{d}")
                m.add(start[i] >= lo).only_enforce_if(x)
                m.add(start[i] <= hi).only_enforce_if(x)
                choice[i, r["res_id"], d] = x
                options.append(x)
                load.setdefault((r["res_id"], d), []).append(dur * x)
                per_res[r["res_id"]].append(
                    m.new_optional_interval_var(start[i], dur, end[i], x, f"iv_{i}_{r['res_id']}_{d}"))
        if not options:
            raise ValueError(f"{i} cannot fit inside the {horizon} h horizon")
        m.add_exactly_one(options)
    for intervals in per_res.values():
        m.add_no_overlap(intervals)
    caps = {r["res_id"]: r["max_per_day"] for r in resources}
    for (rid, _), terms in load.items():
        m.add(sum(terms) <= caps[rid])
    late = []
    for t in tasks:
        i = t["task_id"]
        for dep in t["deps"]:
            m.add(start[i] >= end[dep])
        L = m.new_int_var(0, horizon, f"late_{i}")
        m.add_max_equality(L, [0, end[i] - t["ddl"]])
        late.append((t["prio"], L))
    cmax = m.new_int_var(0, horizon, "makespan")
    m.add_max_equality(cmax, list(end.values()))
    weighted = sum(p * L for p, L in late)
    if objective == "makespan":
        m.minimize(cmax)
    elif objective == "hybrid":
        m.minimize(10 * weighted + cmax)
    else:                                    # lateness first, then earlier finish times
        m.minimize(1000 * weighted + sum(end.values()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 8
    status = solver.solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise ValueError(f"No feasible schedule ({solver.status_name(status)}); try a longer horizon")
    plan = [{"task_id": i, "res_id": rid, "start": solver.value(start[i]), "end": solver.value(end[i])}
            for (i, rid, _), x in choice.items() if solver.value(x)]
    return solver.status_name(status), sorted(plan, key=lambda p: p["start"])
