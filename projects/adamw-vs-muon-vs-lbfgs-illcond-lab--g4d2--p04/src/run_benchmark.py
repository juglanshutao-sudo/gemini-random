"""Equal-Oracle-Evaluation Optimizer Benchmark on Ill-Conditioned Matrix Factorization."""
from __future__ import annotations
import csv
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from optimizers import (
    MatrixFactorizationProblem,
    run_sgd_momentum,
    run_adamw,
    run_muon,
    run_lbfgs,
)

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_all():
    conds = [10.0, 200.0]
    max_evals = 250
    rows = []
    curves = {}
    for cond in conds:
        prob = MatrixFactorizationProblem(m=24, n=24, r=4, cond=cond, seed=42)
        runs = [
            ("SGD+Mom", run_sgd_momentum(prob, lr=0.12, beta=0.9, max_evals=max_evals)),
            ("AdamW", run_adamw(prob, lr=0.04, wd=1e-4, max_evals=max_evals)),
            ("Muon(NS-5)", run_muon(prob, lr=0.025, beta=0.9, max_evals=max_evals)),
            ("L-BFGS(m=10)", run_lbfgs(prob, m_hist=10, max_evals=max_evals)),
        ]
        for oname, hist in runs:
            evals = [h[0] for h in hist]
            losses = [h[1] for h in hist]
            best_loss = min(losses)
            final_loss = losses[-1]
            evals_to_1e3 = next((e for e, l in hist if l <= 1e-3), None)
            rows.append({
                "condition_num": cond,
                "optimizer": oname,
                "oracle_evals": evals[-1],
                "initial_loss": round(losses[0], 6),
                "final_loss": round(final_loss, 8),
                "best_loss": round(best_loss, 8),
                "evals_to_1e-3": evals_to_1e3 if evals_to_1e3 is not None else -1,
            })
            curves[(cond, oname)] = (evals, losses)

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), dpi=140)
    colors = {"SGD+Mom": "#64748b", "AdamW": "#2563eb", "Muon(NS-5)": "#9333ea", "L-BFGS(m=10)": "#16a34a"}
    for idx, cond in enumerate(conds):
        ax = axes[idx]
        for oname, color in colors.items():
            ev, ls = curves[(cond, oname)]
            ax.semilogy(ev, [max(v, 1e-12) for v in ls], lw=1.8, label=oname, color=color)
        ax.set_xlabel("Oracle Function + Gradient Evaluations")
        ax.set_ylabel("Frobenius Loss (log scale)")
        ax.set_title(f"Low-Rank Matrix Factorization (cond={int(cond)})")
        ax.legend(fontsize=8.5)
        ax.grid(True, which="both", alpha=0.25)

    fig.suptitle("Optimizer Convergence Under Equal Oracle Evaluation Budget", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "optimizer_illcond.png")
    plt.close(fig)
    print("P04 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
