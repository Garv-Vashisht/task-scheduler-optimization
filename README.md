# Task Scheduler Optimization System

Assigns tasks to people with skills, shifts, daily limits and dependencies, using a greedy
baseline and Google OR-Tools CP-SAT, with a FastAPI service, SQLite run log and Gantt page.

## Run (Windows)
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m pytest -q
    .venv\Scripts\python report.py
    .venv\Scripts\python -m uvicorn app:app --reload
Open http://127.0.0.1:8000. API docs: /docs

## Results (sample data, 96-hour window)
![CP-SAT](outputs/gantt_cpsat.png)
![Greedy](outputs/gantt_greedy.png)
![What-if](outputs/gantt_whatif.png)
![Comparison](outputs/comparison.png)

## Limitations
Tasks cannot be split across days. No holidays, leave or breaks.
