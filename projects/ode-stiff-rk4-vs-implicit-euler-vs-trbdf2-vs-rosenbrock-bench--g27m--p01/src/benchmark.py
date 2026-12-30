import json, os, time
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from solvers import (
    dahlquist_rhs, dahlquist_jac, dahlquist_exact,
    vanderpol_rhs, vanderpol_jac,
    robertson_rhs, robertson_jac,
    solve_rk4, solve_implicit_euler, solve_trbdf2, solve_rosenbrock2
)

def _time_fn(fn, repeats=5):
    fn()  # warmup
    ts = []
    out = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        out = fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    return out, float(np.median(ts)), float(np.percentile(ts, 75) - np.percentile(ts, 25))

def run_benchmark():
    # 1. Dahlquist Stiff Linear Equation: y' = -50 y, y(0) = 1, t in [0, 0.2] (exact e^-10 ~ 4.54e-5, far above machine eps)
    lam = -50.0
    t_span_d = (0.0, 0.2)
    exact_d = dahlquist_exact(0.2, 1.0, lam)
    hs_d = [0.1, 0.05, 0.025, 0.01, 0.005, 0.002]
    dahlquist_results = {}
    for name in ["RK4", "ImplicitEuler", "TR-BDF2", "Rosenbrock2"]:
        rows = []
        for h in hs_d:
            if name == "RK4":
                fn = lambda h=h: solve_rk4(lambda t, y: dahlquist_rhs(t, y, lam), [1.0], t_span_d, h)
            elif name == "ImplicitEuler":
                fn = lambda h=h: solve_implicit_euler(lambda t, y: dahlquist_rhs(t, y, lam), lambda t, y: dahlquist_jac(t, y, lam), [1.0], t_span_d, h)
            elif name == "TR-BDF2":
                fn = lambda h=h: solve_trbdf2(lambda t, y: dahlquist_rhs(t, y, lam), lambda t, y: dahlquist_jac(t, y, lam), [1.0], t_span_d, h)
            else:
                fn = lambda h=h: solve_rosenbrock2(lambda t, y: dahlquist_rhs(t, y, lam), lambda t, y: dahlquist_jac(t, y, lam), [1.0], t_span_d, h)
            (y, st), med_ms, iqr_ms = _time_fn(fn, repeats=5)
            err = float(np.linalg.norm(y - exact_d, ord=np.inf) / np.linalg.norm(exact_d, ord=np.inf)) if not st["diverged"] else float("inf")
            rows.append({"h": h, "rel_err": err if np.isfinite(err) else None, "diverged": st["diverged"], "median_ms": round(med_ms, 4), "iqr_ms": round(iqr_ms, 4), "f_evals": st["f_evals"], "j_evals": st["j_evals"]})
        dahlquist_results[name] = rows

    # 2. Stiff Van der Pol (mu=50, t in [0, 5]): independent Radau reference (rtol=1e-12, atol=1e-14)
    mu = 50.0
    t_span_v = (0.0, 5.0)
    y0_v = [2.0, 0.0]
    ref_sol = solve_ivp(lambda t, y: vanderpol_rhs(t, y, mu), t_span_v, y0_v, method="Radau", jac=lambda t, y: vanderpol_jac(t, y, mu), rtol=1e-12, atol=1e-14)
    y_ref_v = ref_sol.y[:, -1]
    hs_v = [0.05, 0.025, 0.01, 0.005, 0.0025]
    vdp_results = {}
    for name in ["RK4", "ImplicitEuler", "TR-BDF2", "Rosenbrock2"]:
        rows = []
        for h in hs_v:
            if name == "RK4":
                fn = lambda h=h: solve_rk4(lambda t, y: vanderpol_rhs(t, y, mu), y0_v, t_span_v, h)
            elif name == "ImplicitEuler":
                fn = lambda h=h: solve_implicit_euler(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, h)
            elif name == "TR-BDF2":
                fn = lambda h=h: solve_trbdf2(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, h)
            else:
                fn = lambda h=h: solve_rosenbrock2(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, h)
            (y, st), med_ms, iqr_ms = _time_fn(fn, repeats=5)
            err = float(np.linalg.norm(y - y_ref_v, ord=np.inf) / np.linalg.norm(y_ref_v, ord=np.inf)) if not st["diverged"] else float("inf")
            rows.append({"h": h, "rel_err": err if np.isfinite(err) else None, "diverged": st["diverged"], "median_ms": round(med_ms, 4), "iqr_ms": round(iqr_ms, 4), "f_evals": st["f_evals"], "j_evals": st["j_evals"]})
        vdp_results[name] = rows

    # 3. Robertson Stiff Kinetics (t in [0, 40.0], h=0.05) vs independent Radau reference
    ref_rob = solve_ivp(robertson_rhs, (0.0, 40.0), [1.0, 0.0, 0.0], method="Radau", jac=robertson_jac, rtol=1e-12, atol=1e-14)
    y_ref_r = ref_rob.y[:, -1]
    rob_results = {}
    for name in ["RK4", "ImplicitEuler", "TR-BDF2", "Rosenbrock2"]:
        if name == "RK4":
            fn = lambda: solve_rk4(robertson_rhs, [1.0, 0.0, 0.0], (0.0, 40.0), 0.05)
        elif name == "ImplicitEuler":
            fn = lambda: solve_implicit_euler(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 40.0), 0.05)
        elif name == "TR-BDF2":
            fn = lambda: solve_trbdf2(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 40.0), 0.05)
        else:
            fn = lambda: solve_rosenbrock2(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 40.0), 0.05)
        (y, st), med_ms, iqr_ms = _time_fn(fn, repeats=3)
        err = float(np.linalg.norm(y - y_ref_r, ord=np.inf)) if not st["diverged"] else None
        mass_err = float(abs(np.sum(y) - 1.0)) if not st["diverged"] else None
        rob_results[name] = {"err": err, "mass_conservation_err": mass_err, "diverged": st["diverged"], "median_ms": round(med_ms, 3), "j_evals": st["j_evals"]}

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    out = {"repeats": 5, "dahlquist_lam_neg50_t02": dahlquist_results, "vanderpol_mu50_t5_radau_ref": vdp_results, "robertson_t40_h005_radau_ref": rob_results}
    with open("results/benchmark.json", "w") as f:
        json.dump(out, f, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2), dpi=160)
    colors = {"RK4": "#d62728", "ImplicitEuler": "#ff7f0e", "TR-BDF2": "#1f77b4", "Rosenbrock2": "#2ca02c"}
    markers = {"RK4": "x", "ImplicitEuler": "s", "TR-BDF2": "o", "Rosenbrock2": "^"}

    for name, rows in dahlquist_results.items():
        xs = [r["h"] for r in rows if not r["diverged"] and r["rel_err"] is not None]
        ys = [max(r["rel_err"], 1e-12) for r in rows if not r["diverged"] and r["rel_err"] is not None]
        if xs:
            ax1.loglog(xs, ys, marker=markers[name], color=colors[name], linewidth=2.0, markersize=6, label=name)
    ax1.axvline(2.785 / 50.0, color="#d62728", linestyle="--", alpha=0.65, label=r"RK4 limit ($h\approx 0.0557$)")
    ax1.set_title(r"A. Dahlquist ($y'=-50y$, $t=0.2$) Relative Error vs $h$", fontsize=11, fontweight="bold")
    ax1.set_xlabel(r"Step size $h$")
    ax1.set_ylabel(r"Relative Error $|y(0.2)-e^{-10}| / e^{-10}$")
    ax1.grid(True, which="both", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="upper left", framealpha=0.92)

    for name, rows in vdp_results.items():
        xs = [r["median_ms"] for r in rows if not r["diverged"] and r["rel_err"] is not None]
        ys = [max(r["rel_err"], 1e-12) for r in rows if not r["diverged"] and r["rel_err"] is not None]
        if xs:
            ax2.loglog(xs, ys, marker=markers[name], color=colors[name], linewidth=2.0, markersize=6, label=name)
    ax2.text(0.03, 0.06, "Note: RK4 diverges for h>=0.025\nRef: SciPy Radau (rtol=1e-12, 5 runs)", transform=ax2.transAxes, fontsize=8, bbox=dict(boxstyle="round", facecolor="#f8fafc", alpha=0.9))
    ax2.set_title(r"B. Stiff Van der Pol ($\mu=50$, $t=5$) Work-Precision Pareto", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Median Wall-Clock Runtime (ms, 5 runs)")
    ax2.set_ylabel(r"Relative $L_\infty$ Error vs Radau Reference")
    ax2.grid(True, which="both", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper right", framealpha=0.92)

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 V2 benchmark complete:", json.dumps(rob_results))

if __name__ == "__main__":
    run_benchmark()
