import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def taylor_coeffs_fd(func, n: int, h: float = 1e-3):
    # High-precision Cauchy integral on circle |z|=r in complex plane for analytic functions
    r = 0.12
    N = 128
    theta = 2.0 * np.pi * np.arange(N) / N
    z = r * np.exp(1j * theta)
    fz = func(z)
    fft_vals = np.fft.fft(fz) / N
    coeffs = np.real(fft_vals[: n + 1]) / (r ** np.arange(n + 1))
    return coeffs


def eval_taylor(coeffs: np.ndarray, x: np.ndarray) -> np.ndarray:
    res = np.zeros_like(x, dtype=np.float64)
    for c in coeffs[::-1]:
        res = res * x + c
    return res


def fit_pade(c: np.ndarray, m: int, n: int):
    # Direct linear system for Pade [m/n] from Taylor coefficients c[0..m+n]
    if n == 0:
        return c[: m + 1].copy(), np.array([1.0])
    A = np.zeros((n, n), dtype=np.float64)
    rhs = np.zeros(n, dtype=np.float64)
    for i in range(n):
        rhs[i] = -c[m + 1 + i]
        for j in range(n):
            idx = m + i - j
            A[i, j] = c[idx] if idx >= 0 else 0.0
    q_tail, *_ = np.linalg.lstsq(A, rhs, rcond=None)
    q = np.concatenate([[1.0], q_tail])
    p = np.zeros(m + 1, dtype=np.float64)
    for k in range(m + 1):
        s = 0.0
        for j in range(min(k, n) + 1):
            s += q[j] * c[k - j]
        p[k] = s
    return p, q


def eval_pade(p: np.ndarray, q: np.ndarray, x: np.ndarray) -> np.ndarray:
    num = eval_taylor(p, x)
    den = eval_taylor(q, x)
    return num / np.where(np.abs(den) < 1e-12, np.sign(den) * 1e-12 + 1e-12, den)


def fit_chebyshev(func, deg: int) -> np.ndarray:
    # Chebyshev-Lobatto nodes on [-1, 1] via DCT / discrete orthogonality
    k = np.arange(deg + 1)
    nodes = np.cos(np.pi * k / deg)
    vals = np.real(func(nodes))
    # Exact Chebyshev coefficients via weighted projection
    coeffs = np.zeros(deg + 1, dtype=np.float64)
    w = np.ones(deg + 1)
    w[0] = w[-1] = 0.5
    for j in range(deg + 1):
        T_j = np.cos(j * np.pi * k / deg)
        scale = 1.0 / deg if j in (0, deg) else 2.0 / deg
        coeffs[j] = scale * float(np.sum(w * vals * T_j))
    return coeffs


def eval_chebyshev(coeffs: np.ndarray, x: np.ndarray) -> np.ndarray:
    # Clenshaw recurrence on [-1, 1]
    b1 = np.zeros_like(x, dtype=np.float64)
    b2 = np.zeros_like(x, dtype=np.float64)
    for c in coeffs[:0:-1]:
        b0 = c + 2.0 * x * b1 - b2
        b2 = b1
        b1 = b0
    return coeffs[0] + x * b1 - b2


def floater_hormann_weights(nodes: np.ndarray, d: int = 3) -> np.ndarray:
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
    out = np.zeros_like(x, dtype=np.float64)
    for idx, xi in enumerate(x):
        diff = xi - nodes
        exact = np.where(np.abs(diff) < 1e-14)[0]
        if len(exact) > 0:
            out[idx] = vals[exact[0]]
        else:
            terms = weights / diff
            out[idx] = float(np.sum(terms * vals) / np.sum(terms))
    return out


def run_benchmark():
    x_eval = np.linspace(-1.0, 1.0, 401)
    funcs = {
        "exp_smooth": lambda z: np.exp(z),
        "runge_pole": lambda z: 1.0 / (1.0 + 16.0 * z * z),
        "near_pole_tan": lambda z: np.tan(1.25 * z),
        "steep_tanh": lambda z: np.tanh(6.0 * z),
    }
    degrees = [4, 6, 8, 10, 12]
    methods = ["Taylor", "Pade-[d/2,d/2]", "Chebyshev", "Floater-Hormann"]
    results = {}

    for fname, fn in funcs.items():
        truth = np.real(fn(x_eval))
        results[fname] = {}
        for deg in degrees:
            m = deg // 2
            n = deg - m
            c = taylor_coeffs_fd(fn, deg)
            p_pad, q_pad = fit_pade(c, m, n)
            cheb_c = fit_chebyshev(fn, deg)
            fh_nodes = np.linspace(-1.0, 1.0, deg + 1)
            fh_vals = np.real(fn(fh_nodes))
            fh_w = floater_hormann_weights(fh_nodes, d=min(4, deg))

            evals = {
                "Taylor": lambda: eval_taylor(c, x_eval),
                "Pade-[d/2,d/2]": lambda: eval_pade(p_pad, q_pad, x_eval),
                "Chebyshev": lambda: eval_chebyshev(cheb_c, x_eval),
                "Floater-Hormann": lambda: eval_barycentric_fh(fh_nodes, fh_vals, fh_w, x_eval),
            }
            deg_res = {}
            for mname, efn in evals.items():
                t0 = time.perf_counter()
                pred = efn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                err = np.abs(truth - pred)
                deg_res[mname] = {
                    "linf_err": float(np.max(err)),
                    "l2_err": float(np.sqrt(np.mean(err ** 2))),
                    "eval_ms": round(dt_ms, 4),
                }
            results[fname][f"deg_{deg}"] = deg_res
    return degrees, results


def plot_results(degrees: list, results: dict, out_png: Path):
    colors = {"Taylor": "#D55E00", "Pade-[d/2,d/2]": "#0072B2", "Chebyshev": "#009E73", "Floater-Hormann": "#CC79A7"}
    markers = {"Taylor": "o", "Pade-[d/2,d/2]": "s", "Chebyshev": "^", "Floater-Hormann": "D"}
    methods = ["Taylor", "Pade-[d/2,d/2]", "Chebyshev", "Floater-Hormann"]
    fnames = list(results.keys())
    titles = {
        "exp_smooth": "Smooth Entire: exp(x)",
        "runge_pole": "Runge Function: 1 / (1 + 16x²)",
        "near_pole_tan": "Near-Boundary Pole: tan(1.25x)",
        "steep_tanh": "Steep Transition: tanh(6x)",
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.6), dpi=150)
    for ax, fname in zip(axes.flat, fnames):
        for m in methods:
            ys = [max(results[fname][f"deg_{d}"][m]["linf_err"], 1e-16) for d in degrees]
            ax.plot(degrees, ys, marker=markers[m], lw=2.0, color=colors[m], label=m)
        ax.set_yscale("log")
        ax.set_xticks(degrees)
        ax.set_xlabel("Total Degree / Budget N")
        ax.set_ylabel("Max Error ||f - f_hat||_∞ (log)")
        ax.set_title(titles[fname])
        ax.grid(True, which="both", alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=4, frameon=True)
    fig.suptitle("Function Approximation Benchmark: Taylor vs Padé vs Chebyshev vs Floater-Hormann", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.915])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    degrees, results = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"degrees": degrees, "functions": results}, f, indent=2)
    plot_results(degrees, results, root / "assets" / "benchmark.png")
    print("P01 done")


if __name__ == "__main__":
    main()
