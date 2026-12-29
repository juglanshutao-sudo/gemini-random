#!/usr/bin/env python3
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = pathlib.Path(__file__).resolve().parents[1]
data = json.loads((root / "evidence" / "benchmark_results.json").read_text())

plt.rcParams.update({"figure.facecolor": "#0f1419", "axes.facecolor": "#151c24",
                     "axes.edgecolor": "#304050", "axes.labelcolor": "#e6edf3",
                     "xtick.color": "#9fb0c0", "ytick.color": "#9fb0c0",
                     "text.color": "#e6edf3", "grid.color": "#263340"})

# 1. Work-Precision (NFE vs max|dE/E0|)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
colors = {"rk4": "#f59e0b", "verlet": "#38bdf8", "yoshida4": "#a855f7", "naive_split": "#ef4444", "implicit_midpoint": "#10b981"}
for name in ["rk4", "verlet", "yoshida4"]:
    runs = data["henon_heiles"]["results"][name]
    nfes = [r["total_nfe"] for r in runs]
    errs = [r["max_rel_energy_err"] for r in runs]
    ax1.loglog(nfes, errs, "o-", label=name, color=colors[name], lw=2)
ax1.set_title("Hénon-Heiles (Separable, T=500): Work-Precision")
ax1.set_xlabel("Force Evaluations (NFE)")
ax1.set_ylabel("Max Relative Energy Drift |ΔE/E0|")
ax1.grid(True, which="both", alpha=0.4)
ax1.legend()

for name in ["rk4", "naive_split", "implicit_midpoint"]:
    runs = data["double_pendulum"]["results"][name]
    nfes = [r["total_nfe"] for r in runs]
    errs = [r["max_rel_energy_err"] for r in runs]
    ax2.loglog(nfes, errs, "s-", label=name, color=colors[name], lw=2)
ax2.set_title("Double Pendulum (Non-Separable, T=100): Work-Precision")
ax2.set_xlabel("RHS Evaluations (NFE)")
ax2.set_ylabel("Max Relative Energy Drift |ΔE/E0|")
ax2.grid(True, which="both", alpha=0.4)
ax2.legend()
fig.tight_layout()
fig.savefig(root / "evidence" / "work_precision.png", dpi=150)
plt.close(fig)

# 2. Energy Drift vs Time + Poincaré Section at dt=0.1
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
for name in ["rk4", "verlet", "yoshida4"]:
    r = [x for x in data["henon_heiles"]["results"][name] if abs(x["dt"] - 0.1) < 1e-9][0]
    ax1.semilogy(r["times"], np.maximum(r["rel_errs"], 1e-12), label=f"{name} (dt=0.1)", color=colors[name], lw=1.6)
    pts = np.array(r["poincare"])
    if len(pts) > 0:
        ax2.scatter(pts[:, 0], pts[:, 1], s=14, alpha=0.8, label=name, color=colors[name])
ax1.set_title("Hénon-Heiles Energy Drift Over Time (dt=0.1)")
ax1.set_xlabel("Time t")
ax1.set_ylabel("|ΔE(t)/E0|")
ax1.grid(True, alpha=0.4)
ax1.legend()
ax2.set_title("Poincaré Section (x=0, px>0, dt=0.1)")
ax2.set_xlabel("y")
ax2.set_ylabel("py")
ax2.grid(True, alpha=0.4)
ax2.legend()
fig.tight_layout()
fig.savefig(root / "evidence" / "poincare_and_drift.png", dpi=150)
plt.close(fig)
print("P01 plots saved.")
