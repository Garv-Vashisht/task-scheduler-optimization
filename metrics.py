def kpis(plan, tasks):
    T = {t["task_id"]: t for t in tasks}
    late = {p["task_id"]: max(0, p["end"] - T[p["task_id"]]["ddl"]) for p in plan}
    used = {}
    for p in plan:
        used[p["res_id"]] = used.get(p["res_id"], 0) + p["end"] - p["start"]
    return {"tasks": len(plan), "on_time_pct": round(100 * sum(v == 0 for v in late.values()) / len(plan), 1),
            "total_lateness_h": sum(late.values()),
            "weighted_lateness": sum(T[i]["prio"] * v for i, v in late.items()),
            "makespan_h": max(p["end"] for p in plan), "utilization_h": used}
