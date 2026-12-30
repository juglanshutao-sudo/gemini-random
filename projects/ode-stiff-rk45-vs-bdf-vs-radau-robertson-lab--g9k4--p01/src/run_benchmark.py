"""Run P01 V2 stiff ODE solver benchmark and render 3-panel chart."""
from __future__ import annotations
import json, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ode_solvers import robertson_rhs, robertson_jac, vdp_rhs, vdp_jac, run_solver

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    # 1. Robertson [0, 40]: explicit & implicit + BDF(FD-jac) arm
    t_eval_rob = np.concatenate([[0.0], np.geomspace(1e-4, 40.0, 200)])
    y0_rob = np.array([1.0, 0.0, 0.0])
    ref_rob = run_solver(
        robertson_rhs, robertson_jac, (0.0, 40.0), y0_rob,
        method="Radau", rtol=1e-12, atol=1e-14, t_eval=t_eval_rob, repeats=1
    )
    assert ref_rob["success"], "Reference Radau failed"

    arms = [
        ("RK45", "RK45", False, 3),
        ("DOP853", "DOP853", False, 3),
        ("BDF (analytic-J)", "BDF", True, 7),
        ("BDF (FD-J)", "BDF", False, 7),
        ("Radau (analytic-J)", "Radau", True, 7),
    ]
    rob_records = []
    for rtol in [1e-3, 1e-5, 1e-7]:
        atol = rtol * 1e-4
        for label, m, use_j, reps in arms:
            res = run_solver(
                robertson_rhs, robertson_jac, (0.0, 40.0), y0_rob,
                method=m, rtol=rtol, atol=atol, t_eval=t_eval_rob,
                use_analytic_jac=use_j, repeats=reps
            )
            scale = np.array([[1.0], [1e4], [1.0]])
            err = float(np.max(np.abs((res["y"] - ref_rob["y"]) * scale)))
            mass_drift = float(np.max(np.abs(np.sum(res["y"], axis=0) - 1.0)))
            rob_records.append({
                "problem": "robertson_40",
                "label": label,
                "method": m,
                "analytic_jac": res["analytic_jac"],
                "success": res["success"],
                "rtol": rtol,
                "nfev": res["nfev"],
                "njev": res["njev"],
                "nlu": res["nlu"],
                "total_work": res["total_work"],
                "time_ms_median": res["time_ms_median"],
                "time_ms_iqr": res["time_ms_iqr"],
                "max_weighted_abs_err": err,
                "mass_drift": mass_drift,
            })

    # 2. Stiff Van der Pol scaling for mu in [10, 30, 100, 250] with Radau reference check
    mus = [10.0, 30.0, 100.0, 250.0]
    vdp_records = []
    for mu in mus:
        t_end = 2.0 * mu
        y0_v = np.array([2.0, 0.0])
        t_eval_v = np.linspace(0.0, t_end, 100)
        ref_v = run_solver(vdp_rhs(mu), vdp_jac(mu), (0.0, t_end), y0_v, "Radau", rtol=1e-11, atol=1e-13, t_eval=t_eval_v, repeats=1)
        assert ref_v["success"]
        for label, m, use_j, reps in arms:
            res = run_solver(
                vdp_rhs(mu), vdp_jac(mu), (0.0, t_end), y0_v,
                method=m, rtol=1e-5, atol=1e-8, t_eval=t_eval_v,
                use_analytic_jac=use_j, repeats=min(reps, 5)
            )
            v_err = float(np.max(np.abs(res["y"][0] - ref_v["y"][0])))
            vdp_records.append({
                "problem": "vanderpol",
                "mu": mu,
                "label": label,
                "method": m,
                "success": res["success"],
                "nfev": res["nfev"],
                "njev": res["njev"],
                "nlu": res["nlu"],
                "total_work": res["total_work"],
                "time_ms_median": res["time_ms_median"],
                "time_ms_iqr": res["time_ms_iqr"],
                "max_y1_err": v_err,
            })

    out = {"robertson": rob_records, "vanderpol": vdp_records}
    (RESULTS_DIR / "ode_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    colors = {
        "RK45": "#e63946", "DOP853": "#f4a261",
        "BDF (analytic-J)": "#2a9d8f", "BDF (FD-J)": "#52b788", "Radau (analytic-J)": "#1d3557",
    }
    markers = {"RK45": "^", "DOP853": "s", "BDF (analytic-J)": "o", "BDF (FD-J)": "v", "Radau (analytic-J)": "D"}
    lstyles = {"RK45": "-", "DOP853": "-", "BDF (analytic-J)": "-", "BDF (FD-J)": "--", "Radau (analytic-J)": "-"}

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.3), dpi=160)
    fig.suptitle("Stiff ODE Solver Lab: Explicit (RK45, DOP853) vs Implicit (BDF Analytic/FD, Radau IIA)", fontsize=13.2, fontweight="bold", y=0.99)

    ax = axes[0]
    t_pos = ref_rob["t"][1:]
    ax.semilogx(t_pos, ref_rob["y"][0, 1:], color="#1d3557", lw=2.2, label="y1 (reactant)")
    ax.semilogx(t_pos, 1e4 * ref_rob["y"][1, 1:], color="#e63946", lw=2.2, label="1e4 * y2 (radical)")
    ax.semilogx(t_pos, ref_rob["y"][2, 1:], color="#2a9d8f", lw=2.2, label="y3 (product)")
    ax.set_title("Robertson Kinetics (t in [1e-4, 40])", fontsize=11, fontweight="bold")
    ax.set_xlabel("Time t (log scale)")
    ax.set_ylabel("Concentration (y2 scaled 1e4)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.8)

    ax = axes[1]
    for label, *_ in arms:
        sub = [r for r in vdp_records if r["label"] == label]
        ax.loglog(
            [r["mu"] for r in sub], [r["nfev"] for r in sub],
            color=colors[label], marker=markers[label], ls=lstyles[label], lw=2.0, markersize=6.2, label=label
        )
    ax.set_title("Van der Pol Stiffness Scaling (rtol=1e-5)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Stiffness Parameter mu (log)")
    ax.set_ylabel("RHS Evaluations nfev (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2, loc="upper left")

    ax = axes[2]
    for label, *_ in arms:
        sub = sorted([r for r in rob_records if r["label"] == label], key=lambda x: x["rtol"], reverse=True)
        ax.loglog(
            [r["time_ms_median"] for r in sub],
            [max(r["max_weighted_abs_err"], 1e-11) for r in sub],
            color=colors[label], marker=markers[label], ls=lstyles[label], lw=2.0, markersize=6.8, label=label
        )
    ax.set_title("Robertson Work-Precision Pareto\n(rtol = 1e-3, 1e-5, 1e-7 vs Radau 1e-12 Ref)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Warmed Median Runtime (ms, log)")
    ax.set_ylabel("Max Weighted Abs Error (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.0, loc="lower left")

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "ode_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P01 V2 benchmark")
    for r in rob_records:
        if r["rtol"] == 1e-5:
            print(f"  [Rob rtol=1e-5] {r['label']:18s} nfev={r['nfev']:7d} err={r['max_weighted_abs_err']:.2e} t={r['time_ms_median']:.2f}ms")
    for r in vdp_records:
        if r["mu"] == 250.0:
            print(f"  [VdP mu=250]    {r['label']:18s} nfev={r['nfev']:7d} err={r['max_y1_err']:.2e} t={r['time_ms_median']:.2f}ms")


if __name__ == "__main__":
    main()
