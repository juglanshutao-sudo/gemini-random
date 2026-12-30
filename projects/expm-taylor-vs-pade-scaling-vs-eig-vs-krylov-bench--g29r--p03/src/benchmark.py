import json, os, time
import numpy as np
from scipy.linalg import expm as scipy_expm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from expm_solvers import expm_taylor, expm_pade_scaling, expm_eig, expm_arnoldi_action

def make_matrices(n=16):
    rng = np.random.default_rng(42)
    Q, _ = np.linalg.qr(rng.normal(size=(n, n)))
    sym = Q @ np.diag(np.linspace(-4.0, 2.0, n)) @ Q.T
    skew = (rng.normal(size=(n, n)) * 0.6)
    skew = skew - skew.T
    # Near-defective Jordan-like non-normal matrix (Moler-Van Loan classic stress test)
    non_normal = np.diag(np.full(n, -1.5)) + np.diag(np.full(n - 1, 6.0), k=1) + np.diag(np.full(n - 1, 1e-7), k=-1)
    # High-norm scaled matrix exposing raw Taylor overflow/cancellation
    high_norm = sym * 5.0
    return {"Symmetric": sym, "SkewOrthogonal": skew, "NearDefective": non_normal, "HighNorm(5x)": high_norm}

def run_benchmark():
    mats = make_matrices(16)
    results = {"accuracy": {}, "action_scaling": []}
    for mname, A in mats.items():
        ref = scipy_expm(A)
        ref_norm = float(np.linalg.norm(ref, ord="fro"))
        v = np.ones(A.shape[0]) / np.sqrt(A.shape[0])
        ref_v = ref @ v
        mres = {}
        for sname, fn in [("Taylor(24)", lambda M: expm_taylor(M, 24)), ("Pade6+S&S", expm_pade_scaling), ("EigDecomp", expm_eig)]:
            out = fn(A)
            rel_err = float(np.linalg.norm(out - ref, ord="fro") / max(ref_norm, 1e-15))
            mres[sname] = {"rel_err": rel_err}
        av = expm_arnoldi_action(A, v, m=14)
        mres["Krylov(m=14)"] = {"rel_err": float(np.linalg.norm(av - ref_v) / max(np.linalg.norm(ref_v), 1e-15))}
        results["accuracy"][mname] = mres

    for n in [16, 32, 64, 128]:
        rng = np.random.default_rng(n)
        A = rng.normal(scale=1.0 / np.sqrt(n), size=(n, n))
        v = rng.normal(size=n)
        row = {"n": n}
        for sname, fn in [
            ("Pade6+S&S", lambda: expm_pade_scaling(A) @ v),
            ("EigDecomp", lambda: expm_eig(A) @ v),
            ("Krylov(m=16)", lambda: expm_arnoldi_action(A, v, m=16)),
        ]:
            _ = fn()
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                _ = fn()
                ts.append((time.perf_counter() - t0) * 1000.0)
            row[sname] = float(np.median(ts))
        results["action_scaling"].append(row)

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8), dpi=140)
    colors = {"Taylor(24)": "#d62728", "Pade6+S&S": "#1f77b4", "EigDecomp": "#ff7f0e", "Krylov(m=14)": "#2ca02c"}
    ax = axes[0]
    mnames = list(mats.keys())
    x = np.arange(len(mnames))
    w = 0.2
    for idx, (sname, col) in enumerate(colors.items()):
        vals = [max(results["accuracy"][m][sname]["rel_err"], 1e-16) for m in mnames]
        ax.bar(x + (idx - 1.5) * w, vals, w, color=col, label=sname)
    ax.set_yscale("log")
    ax.set_xticks(x); ax.set_xticklabels(mnames, fontsize=8.5)
    ax.set_ylabel("Relative Error vs SciPy expm (log)")
    ax.set_title("A. Accuracy Across Matrix Families (n=16)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1]
    ns = [r["n"] for r in results["action_scaling"]]
    for sname, col, mk in [("Pade6+S&S", "#1f77b4", "o"), ("EigDecomp", "#ff7f0e", "s"), ("Krylov(m=16)", "#2ca02c", "^")]:
        ax.plot(ns, [r[sname] for r in results["action_scaling"]], marker=mk, linewidth=2, color=col, label=sname)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks(ns); ax.set_xticklabels([str(n) for n in ns]); ax.minorticks_off()
    ax.set_xlabel("Matrix Size n (log)")
    ax.set_ylabel("Median Runtime ms for exp(A)v (log)")
    ax.set_title("B. Matrix-Vector Action Runtime Scaling")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5)

    fig.suptitle("Matrix Exponential Benchmark (Taylor vs Pade S&S vs EigDecomp vs Krylov)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P03 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
