import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def norm_pdf(z):
    return np.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)

def norm_cdf(z):
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))

# Landscapes on [0, 1]^d
def branin_2d(x):
    x1 = x[0] * 15.0 - 5.0
    x2 = x[1] * 15.0
    a, b, c, r, s, t = 1.0, 5.1 / (4 * math.pi**2), 5.0 / math.pi, 6.0, 10.0, 1.0 / (8 * math.pi)
    return float(a * (x2 - b * x1**2 + c * x1 - r)**2 + s * (1 - t) * math.cos(x1) + s)

def rosenbrock_4d(x):
    z = x * 4.0 - 2.0  # [-2, 2]^4, min at 1.0 -> x=0.75
    return float(np.sum(100.0 * (z[1:] - z[:-1]**2)**2 + (1.0 - z[:-1])**2))

def ackley_3d(x):
    z = x * 6.0 - 3.0  # [-3, 3]^3, min at 0 -> x=0.5
    d = len(z)
    t1 = -20.0 * math.exp(-0.2 * math.sqrt(float(np.mean(z**2))))
    t2 = -math.exp(float(np.mean(np.cos(2.0 * math.pi * z))))
    return t1 + t2 + 20.0 + math.e

PROBLEMS = {
    "Branin-2D": {"fn": branin_2d, "dim": 2, "fstar": 0.39788735772973816, "noise": 0.0},
    "Rosenbrock-4D": {"fn": rosenbrock_4d, "dim": 4, "fstar": 0.0, "noise": 0.0},
    "Noisy-Ackley-3D": {"fn": ackley_3d, "dim": 3, "fstar": 0.0, "noise": 0.15},
}

def lhs_init(n, d, rng):
    X = np.zeros((n, d))
    for j in range(d):
        perm = rng.permutation(n)
        X[:, j] = (perm + rng.uniform(0.0, 1.0, size=n)) / n
    return X

def opt_sobol_like(fn, dim, budget, noise, rng, X0, y0_obs, y0_true):
    # Stratified quasi-random continuation
    X_rem = lhs_init(budget - len(X0), dim, rng)
    best_true = [float(np.min(y0_true[:i+1])) for i in range(len(X0))]
    cur_best = best_true[-1]
    for x in X_rem:
        yt = fn(x)
        cur_best = min(cur_best, yt)
        best_true.append(cur_best)
    return best_true

def matern52(X1, X2, ls=0.35):
    dists = np.sqrt(np.maximum(np.sum((X1[:, None, :] - X2[None, :, :])**2, axis=2), 0.0))
    r = math.sqrt(5.0) * dists / ls
    return (1.0 + r + (r * r) / 3.0) * np.exp(-r)

def opt_gp_ei(fn, dim, budget, noise, rng, X0, y0_obs, y0_true):
    X = list(X0)
    y_obs = list(y0_obs)
    best_true = [float(np.min(y0_true[:i+1])) for i in range(len(X0))]
    cur_best = best_true[-1]
    ls = 0.30 * math.sqrt(dim)
    for _ in range(budget - len(X0)):
        Xa = np.array(X)
        ya = np.array(y_obs)
        ym, ys = float(np.mean(ya)), max(float(np.std(ya)), 1e-6)
        yn = (ya - ym) / ys
        nv = (noise / ys)**2 + 1e-4
        K = matern52(Xa, Xa, ls) + nv * np.eye(len(Xa))
        L = np.linalg.cholesky(K)
        alpha = np.linalg.solve(L.T, np.linalg.solve(L, yn))
        C = rng.uniform(0.0, 1.0, size=(256, dim))
        Ks = matern52(C, Xa, ls)
        mu = Ks @ alpha
        v = np.linalg.solve(L, Ks.T)
        var = np.maximum(1.0 - np.sum(v * v, axis=0), 1e-9)
        sd = np.sqrt(var)
        f_best = float(np.min(yn))
        imp = f_best - mu
        z = imp / sd
        ei = imp * norm_cdf(z) + sd * norm_pdf(z)
        x_next = C[int(np.argmax(ei))]
        yt = fn(x_next)
        yo = yt + (rng.normal(0.0, noise) if noise > 0 else 0.0)
        X.append(x_next)
        y_obs.append(yo)
        cur_best = min(cur_best, yt)
        best_true.append(cur_best)
    return best_true

def opt_tpe(fn, dim, budget, noise, rng, X0, y0_obs, y0_true):
    X = list(X0)
    y_obs = list(y0_obs)
    best_true = [float(np.min(y0_true[:i+1])) for i in range(len(X0))]
    cur_best = best_true[-1]
    for _ in range(budget - len(X0)):
        Xa = np.array(X)
        ya = np.array(y_obs)
        order = np.argsort(ya)
        n_good = max(2, int(0.25 * len(ya)))
        Xg = Xa[order[:n_good]]
        Xb = Xa[order[n_good:]]
        bw_g = np.maximum(np.std(Xg, axis=0), 0.05) * (n_good ** (-0.2))
        bw_b = np.maximum(np.std(Xb, axis=0), 0.08) * (len(Xb) ** (-0.2))
        # Sample candidates from good KDE mixture
        idx_c = rng.integers(0, n_good, size=64)
        C = np.clip(Xg[idx_c] + rng.normal(0.0, bw_g, size=(64, dim)), 0.0, 1.0)
        # Evaluate log l(x) - log g(x)
        log_l = np.zeros(64)
        log_g = np.zeros(64)
        for j in range(dim):
            dg = (C[:, j:j+1] - Xg[None, :, j]) / bw_g[j]
            db = (C[:, j:j+1] - Xb[None, :, j]) / bw_b[j]
            log_l += np.log(np.mean(np.exp(-0.5 * dg * dg) / bw_g[j], axis=1) + 1e-12)
            log_g += np.log(np.mean(np.exp(-0.5 * db * db) / bw_b[j], axis=1) + 1e-12)
        x_next = C[int(np.argmax(log_l - log_g))]
        yt = fn(x_next)
        yo = yt + (rng.normal(0.0, noise) if noise > 0 else 0.0)
        X.append(x_next)
        y_obs.append(yo)
        cur_best = min(cur_best, yt)
        best_true.append(cur_best)
    return best_true

def opt_cmaes(fn, dim, budget, noise, rng, X0, y0_obs, y0_true):
    best_true = [float(np.min(y0_true[:i+1])) for i in range(len(X0))]
    cur_best = best_true[-1]
    idx_best = int(np.argmin(y0_obs))
    mean = X0[idx_best].copy()
    sigma = 0.25
    C = np.eye(dim)
    lam = max(6, 4 + int(3 * math.log(dim)))
    mu = lam // 2
    w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
    w /= np.sum(w)
    evals = len(X0)
    while evals < budget:
        eigvals, B = np.linalg.eigh(C)
        eigvals = np.maximum(eigvals, 1e-6)
        D = np.sqrt(eigvals)
        pop_x, pop_y = [], []
        n_gen = min(lam, budget - evals)
        for _ in range(n_gen):
            z = rng.normal(0.0, 1.0, size=dim)
            x = np.clip(mean + sigma * (B @ (D * z)), 0.0, 1.0)
            yt = fn(x)
            yo = yt + (rng.normal(0.0, noise) if noise > 0 else 0.0)
            pop_x.append(x)
            pop_y.append(yo)
            cur_best = min(cur_best, yt)
            best_true.append(cur_best)
            evals += 1
        if len(pop_x) >= mu:
            order = np.argsort(pop_y)[:mu]
            sel = np.array([pop_x[i] for i in order])
            old_mean = mean.copy()
            mean = np.sum(w[:, None] * sel, axis=0)
            diffs = (sel - old_mean) / max(sigma, 1e-6)
            C_mu = sum(w[i] * np.outer(diffs[i], diffs[i]) for i in range(mu))
            C = 0.7 * C + 0.3 * C_mu + 1e-5 * np.eye(dim)
            step_norm = float(np.linalg.norm(mean - old_mean))
            sigma = float(np.clip(sigma * (1.05 if step_norm > 0.1 * sigma else 0.85), 0.01, 0.4))
    return best_true

def run_all():
    budget = 60
    n_init = 10
    seeds = list(range(10, 20))
    algos = {"Sobol-LHS": opt_sobol_like, "GP-EI": opt_gp_ei, "TPE": opt_tpe, "CMA-ES": opt_cmaes}
    summary = {}
    curves = {}

    for pname, pinfo in PROBLEMS.items():
        summary[pname] = {}
        curves[pname] = {}
        fn, dim, fstar, noise = pinfo["fn"], pinfo["dim"], pinfo["fstar"], pinfo["noise"]
        for aname, afn in algos.items():
            all_reg = []
            times = []
            for sd in seeds:
                rng_init = np.random.default_rng(sd * 1009)
                X0 = lhs_init(n_init, dim, rng_init)
                y0_true = [fn(x) for x in X0]
                y0_obs = [yt + (rng_init.normal(0.0, noise) if noise > 0 else 0.0) for yt in y0_true]
                rng_alg = np.random.default_rng(sd * 313 + 7)
                t0 = time.perf_counter()
                hist = afn(fn, dim, budget, noise, rng_alg, X0, y0_obs, y0_true)
                times.append((time.perf_counter() - t0) * 1000.0)
                reg = [max(v - fstar, 1e-7) for v in hist]
                all_reg.append(reg)
            arr = np.array(all_reg)
            curves[pname][aname] = (np.mean(arr, axis=0), np.std(arr, axis=0, ddof=1) / math.sqrt(len(seeds)))
            summary[pname][aname] = {
                "final_regret_mean": float(np.mean(arr[:, -1])),
                "final_regret_std": float(np.std(arr[:, -1], ddof=1)),
                "median_regret": float(np.median(arr[:, -1])),
                "ms_total": float(np.median(times)),
            }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), dpi=150)
    colors = {"Sobol-LHS": "#64748b", "GP-EI": "#2563eb", "TPE": "#d97706", "CMA-ES": "#059669"}
    xs = np.arange(1, budget + 1)
    for idx, pname in enumerate(PROBLEMS):
        ax = axes[idx]
        for aname in algos:
            mean, se = curves[pname][aname]
            ax.plot(xs, mean, color=colors[aname], lw=2.0, label=f"{aname} ({mean[-1]:.3f})")
            ax.fill_between(xs, np.maximum(mean - se, 1e-7), mean + se, color=colors[aname], alpha=0.14)
        ax.set_yscale("log")
        ax.set_xlabel("Function Evaluations")
        if idx == 0:
            ax.set_ylabel("Simple Regret f(x_best) - f* (Log)")
        ax.set_title(f"{pname} (10 seeds)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8, loc="lower left")
    fig.suptitle("Black-Box Optimization (Budget=60): Sobol-LHS vs GP-EI vs TPE vs CMA-ES", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "bo_blackbox_benchmark.png")
    plt.close(fig)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    run_all()
