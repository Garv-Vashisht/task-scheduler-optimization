import pytest
from fastapi.testclient import TestClient
from app import app
from cpsat_solver import solve_cpsat
from data import load_resources, load_tasks
from greedy import greedy_schedule
from metrics import kpis

T, R = load_tasks(), load_resources()

def assert_feasible(plan):
    tasks, res = {t["task_id"]: t for t in T}, {r["res_id"]: r for r in R}
    P = {p["task_id"]: p for p in plan}
    assert set(P) == set(tasks) and len(plan) == len(tasks)
    daily = {}
    for i, p in P.items():
        t, r, day = tasks[i], res[p["res_id"]], p["start"] // 24
        assert t["skill"] in r["skills"] and p["end"] - p["start"] == t["dur"]
        assert day * 24 + r["start"] <= p["start"] and p["end"] <= day * 24 + r["end"]
        assert all(p["start"] >= P[d]["end"] for d in t["deps"])
        daily[p["res_id"], day] = daily.get((p["res_id"], day), 0) + t["dur"]
    assert all(h <= res[rid]["max_per_day"] for (rid, _), h in daily.items())
    for a in plan:
        for b in plan:
            if a is not b and a["res_id"] == b["res_id"]:
                assert a["end"] <= b["start"] or b["end"] <= a["start"]

def test_greedy_feasible():
    assert_feasible(greedy_schedule(T, R))

@pytest.mark.parametrize("objective", ["lateness", "makespan", "hybrid"])
def test_cpsat_feasible(objective):
    assert_feasible(solve_cpsat(T, R, objective=objective)[1])

def test_cpsat_not_worse_than_greedy():
    status, plan = solve_cpsat(T, R)
    assert status == "OPTIMAL"
    assert kpis(plan, T)["weighted_lateness"] <= kpis(greedy_schedule(T, R), T)["weighted_lateness"]

def test_api_errors():
    c = TestClient(app)
    bad = {"task_id": "X", "duration_h": 20, "deadline_h": 30, "priority": 3, "skill": "qa"}
    assert c.post("/whatif", json={"add_task": bad}).status_code == 422
    assert c.post("/solve", json={"engine": "magic"}).status_code == 422
