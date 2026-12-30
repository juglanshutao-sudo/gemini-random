"""Run stiff ODE solver benchmark and render 3-panel publication chart."""
from __future__ import annotations
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ode_solvers import robertson_rhs, robertson_jac, vdp_rhs, vdp_jac, run_solver

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    # 1. Reference solution on Robertson [0, 1e3] (feasible for explicit RK45 too so Pareto is exact!)
    t_eval_rob = np.concatenate([[0.0], np.geomspace(1e-4, 40.0, 200)])
    y0_rob = np.array([1.0, 0.0, 0.0])
    ref_rob = run_solver(
        robertson_rhs, robertson_jac, (0.0, 40.0), y0_rob,
        method="Radau", rtol=1e-12, atol=1e-14, t_eval=t_eval_rob, repeats=1
    )
    assert ref_rob["success"], "Reference Radau failed"

    methods = ["RK45", "DOP853", "BDF", "Radau"]
    rob_records = []
    for rtol in [1e-3, 1e-5, 1e-7]:
        atol = rtol * 1e-4
        for m in methods:
            res = run_solver(
                robertson_rhs, robertson_jac, (0.0, 40.0), y0_rob,
                method=m, rtol=rtol, atol=atol, t_eval=t_eval_rob, repeats=2
            )
            # Scale y2 by 1e4 when computing relative error so trace species matters
            scale = np.array([[1.0], [1e4], [1.0]])
            err = float(np.max(np.abs((res["y"] - ref_rob["y"]) * scale)))
            mass_drift = float(np.max(np.abs(np.sum(res["y"], axis=0) - 1.0)))
            rob_records.append({
                "problem": "robertson_40",
                "method": m,
                "rtol": rtol,
                "nfev": res["nfev"],
                "njev": res["njev"],
                "nlu": res["nlu"],
                "total_work": res["total_work"],
                "time_ms_median": res["time_ms_median"],
                "max_scaled_err": err,
                "mass_drift": mass_drift,
            })

    # 2. Stiff Van der Pol scaling with mu in [10, 50, 200, 500]
    mus = [10.0, 30.0, 100.0, 250.0]
    vdp_records = []
    for mu in mus:
        t_end = 2.0 * mu
        y0_v = np.array([2.0, 0.0])
        for m in methods:
            res = run_solver(
                vdp_rhs(mu), vdp_jac(mu), (0.0, t_end), y0_v,
                method=m, rtol=1e-5, atol=1e-8, repeats=2
            )
            vdp_records.append({
                "problem": "vanderpol",
                "mu": mu,
                "method": m,
                "nfev": res["nfev"],
                "njev": res["njev"],
                "nlu": res["nlu"],
                "total_work": res["total_work"],
                "time_ms_median": res["time_ms_median"],
            })

    out = {"robertson": rob_records, "vanderpol": vdp_records}
    (RESULTS_DIR / "ode_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # 3. Render 3-panel chart
    colors = {"RK45": "#e63946", "DOP853": "#f4a261", "BDF": "#2a9d8f", "Radau": "#1d3557"}
    markers = {"RK45": "^", "DOP853": "s", "BDF": "o", "Radau": "D"}

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("Stiff ODE Solver Lab: Explicit (RK45, DOP853) vs Implicit (BDF, Radau IIA)", fontsize=13.5, fontweight="bold", y=0.99)

    # Panel 1: Robertson chemical trajectories
    ax = axes[0]
    t_pos = ref_rob["t"][1:]
    ax.semilogx(t_pos, ref_rob["y"][0, 1:], color="#1d3557", lw=2.2, label="y1 (reactant)")
    ax.semilogx(t_pos, 1e4 * ref_rob["y"][1, 1:], color="#e63946", lw=2.2, label="1e4 * y2 (radical)")
    ax.semilogx(t_pos, ref_rob["y"][2, 1:], color="#2a9d8f", lw=2.2, label="y3 (product)")
    ax.set_title("Robertson Kinetics (t in [1e-4, 40])", fontsize=11, fontweight="bold")
    ax.set_xlabel("Time t (log scale)")
    ax.set_ylabel("Concentration (y2 scaled 1e4)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=9)

    # Panel 2: Van der Pol nfev vs stiffness mu
    ax = axes[1]
    for m in methods:
        sub = [r for r in vdp_records if r["method"] == m]
        ax.loglog(
            [r["mu"] for r in sub],
            [r["nfev"] for r in sub],
            color=colors[m], marker=markers[m], lw=2.1, markersize=6.5, label=m
        )
    ax.set_title("Van der Pol Stiffness Scaling (rtol=1e-5)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Stiffness Parameter mu (log)")
    ax.set_ylabel("RHS Evaluations nfev (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=9)

    # Panel 3: Robertson Accuracy vs Runtime Pareto
    ax = axes[2]
    for m in methods:
        sub = sorted([r for r in rob_records if r["method"] == m], key=lambda x: x["rtol"], reverse=True)
        ax.loglog(
            [r["time_ms_median"] for r in sub],
            [max(r["max_scaled_err"], 1e-11) for r in sub],
            color=colors[m], marker=markers[m], lw=2.0, markersize=7, label=m
        )
    ax.set_title("Robertson Accuracy-vs-Runtime Pareto\n(rtol = 1e-3, 1e-5, 1e-7)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Warmed Median Runtime (ms, log)")
    ax.set_ylabel("Max Scaled Error vs Exact Ref (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=9, loc="lower left")

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "ode_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P01 V1 benchmark")
    for r in rob_records:
        if r["rtol"] == 1e-5:
            print(f"  [Robertson rtol=1e-5] {r['method']:6s} nfev={r['nfev']:7d} err={r['max_scaled_err']:.2e} t={r['time_ms_median']:.2f}ms")
    for r in vdp_records:
        if r["mu"] == 500.0:
            print(f"  [VdP mu=250]          {r['method']:6s} nfev={r['nfev']:7d} t={r['time_ms_median']:.2f}ms")


if __name__ == "__main__":
    main()
