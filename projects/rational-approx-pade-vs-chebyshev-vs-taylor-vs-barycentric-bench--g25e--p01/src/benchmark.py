"""Function Approximation Benchmark (V2): Taylor vs Robust Pade vs Chebyshev vs Vectorized Floater-Hormann."""
import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def series_div(num: np.ndarray, den: np.ndarray, n: int) -> np.ndarray:
    """Exact power series division num(x) / den(x) up to degree n."""
    out = np.zeros(n + 1, dtype=np.float64)
    for k in range(n + 1):
        s = num[k] if k < len(num) else 0.0
        for j in range(1, min(k, len(den) - 1) + 1):
            s -= den[j] * out[k - j]
        out[k] = s / den[0]
    return out


def exact_taylor_coeffs(fname: str, n: int) -> np.ndarray:
    """Compute machine-precision Taylor coefficients around x=0 without Cauchy-radius amplification."""
    c = np.zeros(n + 1, dtype=np.float64)
    if fname == "exp_smooth":
        fact = 1.0
        for k in range(n + 1):
            if k > 0:
                fact *= k
            c[k] = 1.0 / fact
        return c
    if fname == "runge_pole":
        # 1 / (1 + 16 x^2) = sum_{m>=0} (-16)^m x^{2m}
        for m in range(n // 2 + 1):
            c[2 * m] = (-16.0) ** m
        return c
    if fname == "near_pole_tan":
        # tan(a x) = sin(a x) / cos(a x), a = 1.25
        a = 1.25
        sin_c = np.zeros(n + 1, dtype=np.float64)
        cos_c = np.zeros(n + 1, dtype=np.float64)
        fact = 1.0
        for k in range(n + 1):
            if k > 0:
                fact *= k
            if k % 2 == 0:
                cos_c[k] = ((-1.0) ** (k // 2)) * (a ** k) / fact
            else:
                sin_c[k] = ((-1.0) ** (k // 2)) * (a ** k) / fact
        return series_div(sin_c, cos_c, n)
    if fname == "branch_sqrt":
        # sqrt(1.05 + x) = sqrt(1.05) * (1 + x/1.05)^{1/2}
        a = 1.05
        coef = math.sqrt(a)
        c[0] = coef
        for k in range(1, n + 1):
            coef *= (0.5 - (k - 1)) / (k * a)
            c[k] = coef
        return c
    raise ValueError(f"Unknown function name: {fname}")


def eval_taylor(coeffs: np.ndarray, x: np.ndarray) -> np.ndarray:
    res = np.zeros_like(x, dtype=np.float64)
    for c in coeffs[::-1]:
        res = res * x + c
    return res


def fit_pade(c: np.ndarray, m: int, n: int, tol: float = 1e-12):
    """Robust SVD rank-reduced Pade [m/n] approximant (eliminates Froissart doublets)."""
    if n == 0:
        return c[: m + 1].copy(), np.array([1.0])
    # Iteratively reduce denominator degree n if Hankel matrix is rank-deficient
    cur_n = n
    while cur_n > 0:
        A = np.zeros((cur_n, cur_n), dtype=np.float64)
        rhs = np.zeros(cur_n, dtype=np.float64)
        for i in range(cur_n):
            rhs[i] = -c[m + 1 + i]
            for j in range(cur_n):
                idx = m + i - j
                A[i, j] = c[idx] if idx >= 0 else 0.0
        svals = np.linalg.svd(A, compute_uv=False)
        if len(svals) > 0 and svals[0] > 0 and svals[-1] / svals[0] > tol:
            q_tail = np.linalg.solve(A, rhs)
            q = np.concatenate([[1.0], q_tail])
            break
        cur_n -= 1
    else:
        q = np.array([1.0])

    # Trim negligible trailing denominator coefficients
    while len(q) > 1 and abs(q[-1]) < tol:
        q = q[:-1]

    p = np.zeros(m + 1, dtype=np.float64)
    for k in range(m + 1):
        s = 0.0
        for j in range(min(k, len(q) - 1) + 1):
            s += q[j] * c[k - j]
        p[k] = s
    return p, q


def eval_pade(p: np.ndarray, q: np.ndarray, x: np.ndarray) -> np.ndarray:
    num = eval_taylor(p, x)
    den = eval_taylor(q, x)
    # V2 Fix (R1/R2 P0): safe non-zero clamp for both positive and negative tiny denominators
    safe_den = np.where(np.abs(den) < 1e-12, np.where(den >= 0.0, 1e-12, -1e-12), den)
    return num / safe_den


def fit_chebyshev(func, deg: int) -> np.ndarray:
    k = np.arange(deg + 1)
    nodes = np.cos(np.pi * k / deg)
    vals = np.asarray(func(nodes), dtype=np.float64)
    w = np.ones(deg + 1)
    w[0] = w[-1] = 0.5
    j = np.arange(deg + 1)[:, None]
    T = np.cos(j * np.pi * k[None, :] / deg)
    scale = np.full(deg + 1, 2.0 / deg)
    scale[0] = scale[-1] = 1.0 / deg
    return scale * (T @ (w * vals))


def eval_chebyshev(coeffs: np.ndarray, x: np.ndarray) -> np.ndarray:
    b1 = np.zeros_like(x, dtype=np.float64)
    b2 = np.zeros_like(x, dtype=np.float64)
    for c in coeffs[:0:-1]:
        b0 = c + 2.0 * x * b1 - b2
        b2 = b1
        b1 = b0
    return coeffs[0] + x * b1 - b2


def floater_hormann_weights(nodes: np.ndarray, d: int = 4) -> np.ndarray:
    n = len(nodes) - 1
    d = min(d, n)
    w = np.zeros(n + 1, dtype=np.float64)
    for k in range(n + 1):
        s = 0.0
        for i in range(max(0, k - d), min(k, n - d) + 1):
            prod = 1.0
            for j in range(i, i + d + 1):
                if j != k:
                    prod /= (nodes[k] - nodes[j])
            s += ((-1.0) ** i) * prod
        w[k] = s
    return w


def eval_barycentric_fh(nodes: np.ndarray, vals: np.ndarray, weights: np.ndarray, x: np.ndarray) -> np.ndarray:
    """V2 Fix (R1 P0): Fully vectorized barycentric evaluation with exact-node mask."""
    diff = x[:, None] - nodes[None, :]
    exact_mask = np.abs(diff) < 1e-14
    any_exact = np.any(exact_mask, axis=1)
    safe_diff = np.where(exact_mask, 1.0, diff)
    terms = weights[None, :] / safe_diff
    out = np.sum(terms * vals[None, :], axis=1) / np.sum(terms, axis=1)
    if np.any(any_exact):
        hit_idx = np.argmax(exact_mask[any_exact], axis=1)
        out[any_exact] = vals[hit_idx]
    return out


def time_fn(fn, repeats: int = 50):
    # Warmup
    fn()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter_ns()
        res = fn()
        times.append((time.perf_counter_ns() - t0) / 1e6)
    return res, float(np.median(times)), float(np.percentile(times, 75) - np.percentile(times, 25))


def run_benchmark():
    x_eval = np.linspace(-1.0, 1.0, 401)
    funcs = {
        "exp_smooth": lambda x: np.exp(x),
        "runge_pole": lambda x: 1.0 / (1.0 + 16.0 * x * x),
        "near_pole_tan": lambda x: np.tan(1.25 * x),
        "branch_sqrt": lambda x: np.sqrt(1.05 + x),
    }
    degrees = [4, 6, 8, 10, 12]
    results = {}

    for fname, fn in funcs.items():
        truth = np.asarray(fn(x_eval), dtype=np.float64)
        results[fname] = {}
        for deg in degrees:
            m = deg // 2
            n = deg - m
            c = exact_taylor_coeffs(fname, deg)
            p_pad, q_pad = fit_pade(c, m, n)
            cheb_c = fit_chebyshev(fn, deg)
            fh_nodes = np.linspace(-1.0, 1.0, deg + 1)
            fh_vals = np.asarray(fn(fh_nodes), dtype=np.float64)
            fh_w = floater_hormann_weights(fh_nodes, d=min(4, deg))

            evals = {
                "Taylor": lambda: eval_taylor(c, x_eval),
                "Padé-[N/2,N/2]": lambda: eval_pade(p_pad, q_pad, x_eval),
                "Chebyshev": lambda: eval_chebyshev(cheb_c, x_eval),
                "Floater-Hormann": lambda: eval_barycentric_fh(fh_nodes, fh_vals, fh_w, x_eval),
            }
            deg_res = {}
            for mname, efn in evals.items():
                pred, med_ms, iqr_ms = time_fn(efn, repeats=50)
                err = np.abs(truth - pred)
                deg_res[mname] = {
                    "linf_err": float(np.max(err)),
                    "l2_err": float(np.sqrt(np.mean(err ** 2))),
                    "eval_median_ms": round(med_ms, 5),
                    "eval_iqr_ms": round(iqr_ms, 5),
                }
            results[fname][f"deg_{deg}"] = deg_res
    return degrees, results


def plot_results(degrees: list, results: dict, out_png: Path):
    colors = {"Taylor": "#D55E00", "Padé-[N/2,N/2]": "#0072B2", "Chebyshev": "#009E73", "Floater-Hormann": "#CC79A7"}
    markers = {"Taylor": "o", "Padé-[N/2,N/2]": "s", "Chebyshev": "^", "Floater-Hormann": "D"}
    methods = ["Taylor", "Padé-[N/2,N/2]", "Chebyshev", "Floater-Hormann"]
    fnames = list(results.keys())
    titles = {
        "exp_smooth": r"Smooth Entire: $e^x$ on $[-1, 1]$",
        "runge_pole": r"Runge Rational: $1/(1+16x^2)$ on $[-1, 1]$",
        "near_pole_tan": r"Near-Boundary Pole: $\tan(1.25x)$ on $[-1, 1]$",
        "branch_sqrt": r"Branch Point: $\sqrt{1.05 + x}$ on $[-1, 1]$",
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.6), dpi=150)
    for ax, fname in zip(axes.flat, fnames):
        for m in methods:
            ys = [max(results[fname][f"deg_{d}"][m]["linf_err"], 1e-16) for d in degrees]
            ax.plot(degrees, ys, marker=markers[m], lw=2.0, color=colors[m], label=m)
        ax.set_yscale("log")
        ax.set_xticks(degrees)
        ax.set_xlabel("Total Degree / Node Budget $N$")
        ax.set_ylabel(r"Max Error $\|f - \hat{f}\|_\infty$ (log)")
        ax.set_title(titles[fname])
        ax.grid(True, which="major", alpha=0.35)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=4, frameon=True)
    fig.suptitle("Function Approximation Benchmark on [-1, 1]: Taylor vs Robust Padé vs Chebyshev vs Floater-Hormann", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.915])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    degrees, results = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    payload = {
        "domain": [-1.0, 1.0],
        "eval_grid_points": 401,
        "timing_repeats": 50,
        "degrees": degrees,
        "functions": results,
    }
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump(payload, f, indent=2)
    plot_results(degrees, results, root / "assets" / "benchmark.png")
    print("P01 V2 done")


if __name__ == "__main__":
    main()
