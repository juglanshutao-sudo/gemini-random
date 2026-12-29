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

def branin_2d(x):
    x1 = x[0] * 15.0 - 5.0
    x2 = x[1] * 15.0
    a, b, c, r, s, t = 1.0, 5.1 / (4 * math.pi**2), 5.0 / math.pi, 6.0, 10.0, 1.0 / (8 * math.pi)
    return float(a * (x2 - b * x1**2 + c * x1 - r)**2 + s * (1 - t) * math.cos(x1) + s)

def rosenbrock_4d(x):
    z = x * 4.0 - 2.0
    return float(np.sum(100.0 * (z[1:] - z[:-1]**2)**2 + (1.0 - z[:-1])**2))

def ackley_3d(x):
    z = x * 6.0 - 3.0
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

def opt_lhs_random(fn, dim, budget, noise, rng, X0, y0_obs, y0_true):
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
    # No oracle noise leakage: fixed robust nugget + posterior-mean incumbent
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
        K = matern52(Xa, Xa, ls) + 1e-2 * np.eye(len(Xa))
        L = np.linalg.cholesky(K)
        alpha = np.linalg.solve(L.T, np.linalg.solve(L, yn))
        # Posterior mean incumbent avoids over-exploiting lucky noise draws
        mu_obs = matern52(Xa, Xa, ls) @ alpha
        f_best = float(np.min(mu_obs))
        C = rng.uniform(0.0, 1.0, size=(256, dim))
        Ks = matern52(C, Xa, ls)
        mu = Ks @ alpha
        v = np.linalg.solve(L, Ks.T)
        sd = np.sqrt(np.maximum(1.0 - np.sum(v * v, axis=0), 1e-9))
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
    # Proper Bergstra/Optuna TPE with uniform prior mixture & matched 256-candidate budget
    X = list(X0)
    y_obs = list(y0_obs)
    best_true = [float(np.min(y0_true[:i+1])) for i in range(len(X0))]
    cur_best = best_true[-1]
    prior_w = 1.0
    for _ in range(budget - len(X0)):
        Xa = np.array(X)
        ya = np.array(y_obs)
        order = np.argsort(ya)
        n_good = max(2, int(0.20 * len(ya)))
        Xg = Xa[order[:n_good]]
        Xb = Xa[order[n_good:]]
        bw_g = np.clip(np.std(Xg, axis=0) * (n_good ** (-0.2)), 0.02, 0.25)
        bw_b = np.clip(np.std(Xb, axis=0) * (len(Xb) ** (-0.2)), 0.05, 0.35)
        # 256 candidates (80% from good KDE + 20% uniform prior)
        n_kde = 204
        idx_c = rng.integers(0, n_good, size=n_kde)
        C_kde = np.clip(Xg[idx_c] + rng.normal(0.0, bw_g, size=(n_kde, dim)), 0.0, 1.0)
        C_uni = rng.uniform(0.0, 1.0, size=(256 - n_kde, dim))
        C = np.vstack([C_kde, C_uni])
        log_l = np.zeros(len(C))
        log_g = np.zeros(len(C))
        for j in range(dim):
            dg = (C[:, j:j+1] - Xg[None, :, j]) / bw_g[j]
            db = (C[:, j:j+1] - Xb[None, :, j]) / bw_b[j]
            pg = (np.sum(np.exp(-0.5 * dg * dg) / (bw_g[j] * math.sqrt(2*math.pi)), axis=1) + prior_w) / (n_good + prior_w)
            pb = (np.sum(np.exp(-0.5 * db * db) / (bw_b[j] * math.sqrt(2*math.pi)), axis=1) + prior_w) / (len(Xb) + prior_w)
            log_l += np.log(pg + 1e-12)
            log_g += np.log(pb + 1e-12)
        x_next = C[int(np.argmax(log_l - log_g))]
        yt = fn(x_next)
        yo = yt + (rng.normal(0.0, noise) if noise > 0 else 0.0)
        X.append(x_next)
        y_obs.append(yo)
        cur_best = min(cur_best, yt)
        best_true.append(cur_best)
    return best_true

def opt_cmaes(fn, dim, budget, noise, rng, X0, y0_obs, y0_true):
    # Canonical CMA-ES with CSA (p_sigma) + rank-1 (p_c) + rank-mu covariance updates
    best_true = [float(np.min(y0_true[:i+1])) for i in range(len(X0))]
    cur_best = best_true[-1]
    mean = X0[int(np.argmin(y0_obs))].copy()
    sigma = 0.25
    C = np.eye(dim)
    p_s = np.zeros(dim)
    p_c = np.zeros(dim)
    lam = max(6, 4 + int(3 * math.log(dim)))
    mu = lam // 2
    w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
    w /= np.sum(w)
    mu_eff = 1.0 / float(np.sum(w * w))
    c_s = (mu_eff + 2.0) / (dim + mu_eff + 5.0)
    d_s = 1.0 + 2.0 * max(0.0, math.sqrt((mu_eff - 1.0) / (dim + 1.0)) - 1.0) + c_s
    c_c = (4.0 + mu_eff / dim) / (dim + 4.0 + 2.0 * mu_eff / dim)
    c_1 = 2.0 / ((dim + 1.3) ** 2 + mu_eff)
    c_mu = min(1.0 - c_1, 2.0 * (mu_eff - 2.0 + 1.0 / mu_eff) / ((dim + 2.0) ** 2 + mu_eff))
    chi_n = math.sqrt(dim) * (1.0 - 1.0 / (4.0 * dim) + 1.0 / (21.0 * dim * dim))
    evals = len(X0)
    while evals < budget:
        eigvals, B = np.linalg.eigh(0.5 * (C + C.T))
        eigvals = np.maximum(eigvals, 1e-8)
        D = np.sqrt(eigvals)
        invsqrtC = B @ np.diag(1.0 / D) @ B.T
        pop_y_vec, pop_f = [], []
        n_gen = min(lam, budget - evals)
        for _ in range(n_gen):
            z = rng.normal(0.0, 1.0, size=dim)
            y_vec = B @ (D * z)
            x = np.clip(mean + sigma * y_vec, 0.0, 1.0)
            yt = fn(x)
            yo = yt + (rng.normal(0.0, noise) if noise > 0 else 0.0)
            pop_y_vec.append(y_vec)
            pop_f.append(yo)
            cur_best = min(cur_best, yt)
            best_true.append(cur_best)
            evals += 1
        if len(pop_f) >= mu:
            order = np.argsort(pop_f)[:mu]
            y_w = sum(w[i] * pop_y_vec[order[i]] for i in range(mu))
            mean = np.clip(mean + sigma * y_w, 0.0, 1.0)
            p_s = (1.0 - c_s) * p_s + math.sqrt(c_s * (2.0 - c_s) * mu_eff) * (invsqrtC @ y_w)
            p_c = (1.0 - c_c) * p_c + math.sqrt(c_c * (2.0 - c_c) * mu_eff) * y_w
            C_mu = sum(w[i] * np.outer(pop_y_vec[order[i]], pop_y_vec[order[i]]) for i in range(mu))
            C = (1.0 - c_1 - c_mu) * C + c_1 * np.outer(p_c, p_c) + c_mu * C_mu + 1e-6 * np.eye(dim)
            sigma = float(np.clip(sigma * math.exp((c_s / d_s) * (np.linalg.norm(p_s) / chi_n - 1.0)), 1e-3, 0.5))
    return best_true

def run_all():
    budget = 60
    n_init = 10
    seeds = list(range(10, 20))
    algos = {"LHS-Random": opt_lhs_random, "GP-EI": opt_gp_ei, "TPE": opt_tpe, "CMA-ES": opt_cmaes}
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
                "iqr_regret": float(np.percentile(arr[:, -1], 75) - np.percentile(arr[:, -1], 25)),
                "ms_total": float(np.median(times)),
            }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.8), dpi=150)
    colors = {"LHS-Random": "#64748b", "GP-EI": "#2563eb", "TPE": "#d97706", "CMA-ES": "#059669"}
    xs = np.arange(1, budget + 1)
    for idx, pname in enumerate(PROBLEMS):
        ax = axes[idx]
        for aname in algos:
            mean, se = curves[pname][aname]
            med = summary[pname][aname]["median_regret"]
            ax.plot(xs, mean, color=colors[aname], lw=2.0, label=f"{aname} (med={med:.3f})")
            ax.fill_between(xs, np.maximum(mean - se, 1e-7), mean + se, color=colors[aname], alpha=0.14)
        ax.set_yscale("log")
        ax.set_xlabel("Function Evaluations")
        if idx == 0:
            ax.set_ylabel("Simple Regret f(x_best) - f* (Log, mean ± 1 SE)")
        title_extra = " [sigma=0.15]" if PROBLEMS[pname]["noise"] > 0 else ""
        ax.set_title(f"{pname}{title_extra} (10 seeds)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8, loc="lower left")
    fig.suptitle("Black-Box Optimization (Budget=60): LHS-Random vs GP-EI vs TPE (Prior) vs CMA-ES (CSA)", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "bo_blackbox_benchmark.png")
    plt.close(fig)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    run_all()
