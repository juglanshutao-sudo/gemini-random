"""V2 Optimizer Benchmark: normalized ||M||_F=1.0, matched cosine decay, 3-seed means, wall-clock ms, sci-notation."""
from __future__ import annotations
import csv
import json
import pathlib
import time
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
    seeds = [42, 43, 44]
    rows = []
    curves = {}
    for cond in conds:
        opt_fns = [
            ("SGD+Mom(cos)", lambda p: run_sgd_momentum(p, lr=0.2, beta=0.9, max_evals=max_evals)),
            ("AdamW(cos)", lambda p: run_adamw(p, lr=0.05, wd=1e-4, max_evals=max_evals)),
            ("Muon(NS-5,cos)", lambda p: run_muon(p, lr=0.04, beta=0.9, max_evals=max_evals)),
            ("L-BFGS(m=10)", lambda p: run_lbfgs(p, m_hist=10, max_evals=max_evals)),
        ]
        for oname, fn in opt_fns:
            final_rels, evals_to_1e4, wall_ms_list = [], [], []
            rep_curve = None
            for s in seeds:
                prob = MatrixFactorizationProblem(m=24, n=24, r=4, cond=cond, seed=s)
                t0 = time.perf_counter()
                hist = fn(prob)
                wall_ms_list.append((time.perf_counter() - t0) * 1000.0)
                init_l = hist[0][1]
                rel = [l / init_l for _, l in hist]
                final_rels.append(rel[-1])
                hit = next((e for (e, _), r in zip(hist, rel) if r <= 1e-4), None)
                if hit is not None:
                    evals_to_1e4.append(hit)
                if s == seeds[0]:
                    rep_curve = ([e for e, _ in hist], rel)
            rows.append({
                "condition_num": int(cond),
                "optimizer": oname,
                "seeds": len(seeds),
                "final_rel_loss_mean": f"{float(np.mean(final_rels)):.3e}",
                "evals_to_rel_1e-4": round(float(np.mean(evals_to_1e4)), 1) if evals_to_1e4 else -1,
                "wall_ms_mean": round(float(np.mean(wall_ms_list)), 2),
            })
            curves[(cond, oname)] = rep_curve

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.7), dpi=140)
    colors = {"SGD+Mom(cos)": "#64748b", "AdamW(cos)": "#2563eb", "Muon(NS-5,cos)": "#9333ea", "L-BFGS(m=10)": "#16a34a"}
    for idx, cond in enumerate(conds):
        ax = axes[idx]
        for oname, color in colors.items():
            ev, rel = curves[(cond, oname)]
            ax.semilogy(ev, [max(v, 1e-12) for v in rel], lw=1.8, label=oname, color=color)
        ax.set_xlabel("Oracle Function + Gradient Evaluations")
        ax.set_ylabel("Relative Loss L(t)/L(0) (log scale)")
        ax.set_title(f"Normalized Matrix Factorization (cond={int(cond)}, ||M||_F=1)")
        ax.legend(fontsize=8.5)
        ax.grid(True, which="both", alpha=0.25)

    fig.suptitle("Optimizer V2 Convergence (Matched Cosine LR Decay + Equal Oracle Budget)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "optimizer_illcond.png")
    plt.close(fig)
    print("P04 V2 complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
