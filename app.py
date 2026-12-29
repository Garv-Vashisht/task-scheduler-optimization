import json, sqlite3
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from cpsat_solver import solve_cpsat
from data import ROOT, load_resources, load_tasks
from greedy import greedy_schedule
from metrics import kpis

app = FastAPI(title="Task Scheduler")

class Task(BaseModel):
    task_id: str = Field(min_length=1)
    duration_h: int = Field(ge=1)
    deadline_h: int = Field(ge=0)
    priority: int = Field(ge=1, le=5)
    skill: str
    depends_on: str = ""

class SolveReq(BaseModel):
    engine: Literal["cpsat", "greedy"] = "cpsat"
    horizon: int = Field(96, ge=24, le=336)
    objective: Literal["lateness", "makespan", "hybrid"] = "lateness"
    add_task: Task | None = None
    shift_end: dict[str, int] = {}

def run(req):
    tasks, resources = load_tasks(), load_resources()
    if req.add_task:
        t = req.add_task
        tasks.append({"task_id": t.task_id, "dur": t.duration_h, "ddl": t.deadline_h, "prio": t.priority,
                      "skill": t.skill, "deps": [d for d in t.depends_on.split("|") if d]})
    for r in resources:
        r["end"] = min(24, req.shift_end.get(r["res_id"], r["end"]))
    try:
        if req.engine == "greedy":
            status, plan = "HEURISTIC", greedy_schedule(tasks, resources, req.horizon)
        else:
            status, plan = solve_cpsat(tasks, resources, req.horizon, req.objective)
    except ValueError as e:
        raise HTTPException(422, str(e))
    out = {"engine": req.engine, "status": status, "plan": plan, "kpis": kpis(plan, tasks)}
    db = sqlite3.connect(ROOT / "sched.db")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, engine TEXT, result TEXT)")
        db.execute("INSERT INTO runs(engine, result) VALUES(?, ?)", (req.engine, json.dumps(out)))
    db.close()
    return out

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.post("/solve")
def solve(req: SolveReq):
    return run(req)

@app.post("/whatif")
def whatif(req: SolveReq):
    return run(req)

@app.get("/tasks")
def tasks():
    return load_tasks()
