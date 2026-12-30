import cmath, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from stencils import forward_diff, central_diff_2, central_diff_4, complex_step_diff

def f_analytic(x):
    return cmath.exp(x) / (cmath.cos(x) ** 3 + cmath.sin(x) ** 3) if isinstance(x, complex) else np.exp(x) / (np.cos(x) ** 3 + np.sin(x) ** 3)

def f_analytic_exact_deriv(x):
    c, s = np.cos(x), np.sin(x)
    denom = c ** 3 + s ** 3
    num = np.exp(x) * (denom - 3.0 * (-c ** 2 * s + s ** 2 * c))
    return float(num / (denom ** 2))

def f_oscillatory(x):
    return cmath.sin(10.0 * x) * cmath.exp(-0.5 * x) if isinstance(x, complex) else float(np.sin(10.0 * x) * np.exp(-0.5 * x))

def f_oscillatory_exact_deriv(x):
    return float(np.exp(-0.5 * x) * (10.0 * np.cos(10.0 * x) - 0.5 * np.sin(10.0 * x)))

def run_benchmark():
    hs = np.geomspace(1e-16, 1e-1, 31)
    cases = {
        "MartinsAnalytic(x=1.5)": (f_analytic, f_analytic_exact_deriv, 1.5),
        "OscillatoryDamped(x=0.7)": (f_oscillatory, f_oscillatory_exact_deriv, 0.7),
    }
    methods = {
        "Forward O(h)": forward_diff,
        "Central-2 O(h^2)": central_diff_2,
        "Central-4 O(h^4)": central_diff_4,
        "ComplexStep O(h^2)": complex_step_diff,
    }
    results = {"hs": [float(h) for h in hs], "cases": {}}
    for cname, (f, df, x0) in cases.items():
        exact = df(x0)
        cres = {"exact": exact, "methods": {}}
        for mname, mfn in methods.items():
            errs = []
            for h in hs:
                est = mfn(f, x0, float(h))
                rel = abs(est - exact) / max(abs(exact), 1e-15)
                errs.append(float(rel))
            best_idx = int(np.argmin(errs))
            cres["methods"][mname] = {
                "rel_errs": errs,
                "min_rel_err": float(errs[best_idx]),
                "opt_h": float(hs[best_idx]),
            }
        results["cases"][cname] = cres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8), dpi=140)
    colors = {"Forward O(h)": "#d62728", "Central-2 O(h^2)": "#ff7f0e", "Central-4 O(h^4)": "#2ca02c", "ComplexStep O(h^2)": "#1f77b4"}
    markers = {"Forward O(h)": "s", "Central-2 O(h^2)": "^", "Central-4 O(h^4)": "D", "ComplexStep O(h^2)": "o"}
    for ax, cname in zip(axes, cases.keys()):
        for mname in methods:
            ys = np.maximum(results["cases"][cname]["methods"][mname]["rel_errs"], 1e-17)
            ax.loglog(hs, ys, marker=markers[mname], markersize=3.8, linewidth=1.8, color=colors[mname], label=mname)
        ax.axhline(2.22e-16, color="gray", linestyle=":", linewidth=1.2, label="IEEE-754 eps (2.2e-16)")
        ax.set_title(cname)
        ax.set_xlabel("Step Size h (log)")
        ax.set_ylabel("Relative Error |est - exact| / |exact| (log)")
        ax.set_ylim(5e-18, 2.0)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower left", fontsize=7.8, framealpha=0.9)

    fig.suptitle("Numerical Differentiation Benchmark (Truncation vs Subtractive Cancellation)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P04 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
