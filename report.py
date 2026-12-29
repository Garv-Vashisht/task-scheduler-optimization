import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cpsat_solver import solve_cpsat
from data import ROOT, load_resources, load_tasks
from greedy import greedy_schedule
from metrics import kpis

T, R = load_tasks(), load_resources()
res = {"greedy": kpis(greedy_schedule(T, R), T), "cp-sat": kpis(solve_cpsat(T, R)[1], T)}
(ROOT / "outputs").mkdir(exist_ok=True)
keys = ["on_time_pct", "total_lateness_h", "weighted_lateness", "makespan_h"]
fig, axes = plt.subplots(1, 4, figsize=(14, 4))
for ax, k in zip(axes, keys):
    ax.bar_label(ax.bar(list(res), [r[k] for r in res.values()], color=["#999", "#2e7d32"])); ax.set_title(k)
plt.tight_layout(); plt.savefig(ROOT / "outputs" / "comparison.png", dpi=130)
for n, r in res.items():
    print(n, {k: r[k] for k in keys})
