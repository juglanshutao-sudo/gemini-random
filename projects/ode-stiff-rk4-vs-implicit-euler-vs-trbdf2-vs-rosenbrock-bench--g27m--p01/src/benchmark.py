import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from solvers import (
    dahlquist_rhs, dahlquist_jac, dahlquist_exact,
    vanderpol_rhs, vanderpol_jac,
    robertson_rhs, robertson_jac,
    solve_rk4, solve_implicit_euler, solve_trbdf2, solve_rosenbrock2
)

def run_benchmark():
    # 1. Dahlquist Stiff Linear Equation: y' = -50 y, y(0) = 1, t in [0, 1]
    lam = -50.0
    t_span_d = (0.0, 1.0)
    exact_d = dahlquist_exact(1.0, 1.0, lam)
    hs_d = [0.2, 0.1, 0.05, 0.025, 0.01, 0.005, 0.002]
    dahlquist_results = {}
    for name in ["RK4", "ImplicitEuler", "TR-BDF2", "Rosenbrock2"]:
        rows = []
        for h in hs_d:
            t0 = time.perf_counter()
            if name == "RK4":
                y, st = solve_rk4(lambda t, y: dahlquist_rhs(t, y, lam), [1.0], t_span_d, h)
            elif name == "ImplicitEuler":
                y, st = solve_implicit_euler(lambda t, y: dahlquist_rhs(t, y, lam), lambda t, y: dahlquist_jac(t, y, lam), [1.0], t_span_d, h)
            elif name == "TR-BDF2":
                y, st = solve_trbdf2(lambda t, y: dahlquist_rhs(t, y, lam), lambda t, y: dahlquist_jac(t, y, lam), [1.0], t_span_d, h)
            else:
                y, st = solve_rosenbrock2(lambda t, y: dahlquist_rhs(t, y, lam), lambda t, y: dahlquist_jac(t, y, lam), [1.0], t_span_d, h)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            err = float(np.linalg.norm(y - exact_d, ord=np.inf)) if not st["diverged"] else float("inf")
            rows.append({"h": h, "err": err if np.isfinite(err) else None, "diverged": st["diverged"], "ms": dt_ms, "f_evals": st["f_evals"], "j_evals": st["j_evals"]})
        dahlquist_results[name] = rows

    # 2. Stiff Van der Pol (mu=50, t in [0, 5]): reference via TR-BDF2 at h=0.00025
    mu = 50.0
    t_span_v = (0.0, 5.0)
    y0_v = [2.0, 0.0]
    y_ref_v, _ = solve_trbdf2(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, 0.0005)
    hs_v = [0.05, 0.025, 0.01, 0.005, 0.0025]
    vdp_results = {}
    for name in ["RK4", "ImplicitEuler", "TR-BDF2", "Rosenbrock2"]:
        rows = []
        for h in hs_v:
            times = []
            for _ in range(3):
                t0 = time.perf_counter()
                if name == "RK4":
                    y, st = solve_rk4(lambda t, y: vanderpol_rhs(t, y, mu), y0_v, t_span_v, h)
                elif name == "ImplicitEuler":
                    y, st = solve_implicit_euler(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, h)
                elif name == "TR-BDF2":
                    y, st = solve_trbdf2(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, h)
                else:
                    y, st = solve_rosenbrock2(lambda t, y: vanderpol_rhs(t, y, mu), lambda t, y: vanderpol_jac(t, y, mu), y0_v, t_span_v, h)
                times.append((time.perf_counter() - t0) * 1000.0)
            err = float(np.linalg.norm(y - y_ref_v, ord=np.inf) / np.linalg.norm(y_ref_v, ord=np.inf)) if not st["diverged"] else float("inf")
            rows.append({"h": h, "rel_err": err if np.isfinite(err) else None, "diverged": st["diverged"], "median_ms": float(np.median(times)), "f_evals": st["f_evals"], "j_evals": st["j_evals"]})
        vdp_results[name] = rows

    # 3. Robertson Chemical Kinetics (t in [0, 1.0], stiffness ratio ~1e9)
    y_ref_r, _ = solve_trbdf2(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 1.0), 0.0005)
    rob_results = {}
    for name in ["RK4", "ImplicitEuler", "TR-BDF2", "Rosenbrock2"]:
        t0 = time.perf_counter()
        if name == "RK4":
            y, st = solve_rk4(robertson_rhs, [1.0, 0.0, 0.0], (0.0, 1.0), 0.001)
        elif name == "ImplicitEuler":
            y, st = solve_implicit_euler(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 1.0), 0.001)
        elif name == "TR-BDF2":
            y, st = solve_trbdf2(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 1.0), 0.001)
        else:
            y, st = solve_rosenbrock2(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 1.0), 0.001)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        err = float(np.linalg.norm(y - y_ref_r, ord=np.inf)) if not st["diverged"] else None
        mass_err = float(abs(np.sum(y) - 1.0)) if not st["diverged"] else None
        rob_results[name] = {"err": err, "mass_conservation_err": mass_err, "diverged": st["diverged"], "ms": dt_ms, "j_evals": st["j_evals"]}

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    out = {"dahlquist_lam_neg50": dahlquist_results, "vanderpol_mu50": vdp_results, "robertson_t1_h0005": rob_results}
    with open("results/benchmark.json", "w") as f:
        json.dump(out, f, indent=2)

    # Plot 2-panel benchmark figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=160)
    colors = {"RK4": "#d62728", "ImplicitEuler": "#ff7f0e", "TR-BDF2": "#1f77b4", "Rosenbrock2": "#2ca02c"}
    markers = {"RK4": "x", "ImplicitEuler": "s", "TR-BDF2": "o", "Rosenbrock2": "^"}

    for name, rows in dahlquist_results.items():
        xs = [r["h"] for r in rows if not r["diverged"] and r["err"] is not None]
        ys = [max(r["err"], 1e-16) for r in rows if not r["diverged"] and r["err"] is not None]
        if xs:
            ax1.loglog(xs, ys, marker=markers[name], color=colors[name], linewidth=2.0, markersize=6, label=name)
    ax1.axvline(2.785 / 50.0, color="#d62728", linestyle="--", alpha=0.6, label="RK4 stability limit (h≈0.0557)")
    ax1.set_title("A. Dahlquist Stiff Test ($y'=-50y$, $t=1$) Accuracy vs Step Size", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Step size $h$")
    ax1.set_ylabel("Global Error $|y(1) - e^{-50}|$")
    ax1.grid(True, which="both", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="lower right")

    for name, rows in vdp_results.items():
        xs = [r["median_ms"] for r in rows if not r["diverged"] and r["rel_err"] is not None]
        ys = [max(r["rel_err"], 1e-12) for r in rows if not r["diverged"] and r["rel_err"] is not None]
        if xs:
            ax2.loglog(xs, ys, marker=markers[name], color=colors[name], linewidth=2.0, markersize=6, label=name)
    ax2.set_title("B. Stiff Van der Pol ($\mu=50$, $t=5$) Work-Precision Pareto", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Median Wall-Clock Runtime (ms)")
    ax2.set_ylabel("Relative $L_\infty$ Error vs Reference")
    ax2.grid(True, which="both", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper right")

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 benchmark complete:", json.dumps(rob_results))

if __name__ == "__main__":
    run_benchmark()
