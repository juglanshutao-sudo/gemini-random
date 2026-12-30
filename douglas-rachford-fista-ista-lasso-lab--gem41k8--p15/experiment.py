#!/usr/bin/env python3
"""
P15 Exploratory R&D Lab: LASSO Splitting Solvers under Equal Wall-Clock Budget (V3)
Douglas-Rachford Splitting (Woodbury Cholesky) vs FISTA vs ISTA vs Subgradient Descent.
12-seed reproducible benchmark (seeds 4101..4112), paired t-tests (df=11, t_crit=2.201),
equal wall-clock compute budget (2.5 ms/run) & solver-independent KKT-verified f*.
"""
import argparse, json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4101, 4113))
T_CRIT = 2.201
BUDGET_MS = 2.5


def paired_ttest(a, b):
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    md = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    if sd < 1e-15:
        return md, sd, 0.0, False
    t_stat = md / (sd / math.sqrt(len(d)))
    return md, sd, float(t_stat), bool(t_stat < -T_CRIT)


def lasso_obj(A, b, x, lam):
    r = A @ x - b
    return float(0.5 * np.dot(r, r) + lam * np.sum(np.abs(x)))


def kkt_residual(A, b, x, lam):
    """Solver-independent LASSO optimality residual: ||x - prox_{lam ||.||_1}(x - grad)||_inf."""
    g = A.T @ (A @ x - b)
    prox = np.sign(x - g) * np.maximum(np.abs(x - g) - lam, 0.0)
    return float(np.max(np.abs(x - prox)))


def soft_thresh(v, tau):
    return np.sign(v) * np.maximum(np.abs(v) - tau, 0.0)


def generate_lasso(seed, m=90, n=120, rho=0.92, s_true=12):
    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    cov = rho ** np.abs(idx[:, None] - idx[None, :])
    L_cov = np.linalg.cholesky(cov)
    A = (rng.normal(0.0, 1.0, size=(m, n)) @ L_cov.T) / math.sqrt(m)
    x_true = np.zeros(n)
    supp = rng.choice(n, size=s_true, replace=False)
    x_true[supp] = rng.choice([-1.0, 1.0], size=s_true) * rng.uniform(0.8, 2.2, size=s_true)
    b = A @ x_true + rng.normal(0.0, 0.08, size=m)
    lam = 0.08 * float(np.max(np.abs(A.T @ b)))
    return A, b, lam


def solve_drs_woodbury(A, b, lam, gamma=1.0, budget_ms=None, max_iter=5000):
    """Douglas-Rachford Splitting using Woodbury m x m Cholesky factorization (m < n)."""
    t0 = time.perf_counter()
    m, n = A.shape
    # (I_n + gamma A^T A)^{-1} v = v - gamma A^T (I_m + gamma A A^T)^{-1} A v
    M_small = np.eye(m) + gamma * (A @ A.T)
    L = np.linalg.cholesky(M_small)
    Atb = A.T @ b
    z = np.zeros(n)
    x = np.zeros(n)
    iters = 0
    for k in range(max_iter):
        x = soft_thresh(z, gamma * lam)
        rhs = 2.0 * x - z + gamma * Atb
        # Solve (I + gamma A^T A) y = rhs via Woodbury
        Av = A @ rhs
        w = np.linalg.solve(L, Av)
        u = np.linalg.solve(L.T, w)
        y = rhs - gamma * (A.T @ u)
        z = z + y - x
        iters = k + 1
        if budget_ms is not None and (time.perf_counter() - t0) * 1000.0 >= budget_ms:
            break
    x = soft_thresh(z, gamma * lam)
    return x, (time.perf_counter() - t0) * 1000.0, iters


def solve_fista(A, b, lam, budget_ms=None, max_iter=5000):
    t0 = time.perf_counter()
    L_lip = float(np.linalg.norm(A, 2) ** 2) + 1e-12
    step = 1.0 / L_lip
    x = np.zeros(A.shape[1])
    y = x.copy()
    t = 1.0
    iters = 0
    for k in range(max_iter):
        grad = A.T @ (A @ y - b)
        x_next = soft_thresh(y - step * grad, step * lam)
        t_next = 0.5 * (1.0 + math.sqrt(1.0 + 4.0 * t * t))
        y = x_next + ((t - 1.0) / t_next) * (x_next - x)
        x, t = x_next, t_next
        iters = k + 1
        if budget_ms is not None and (time.perf_counter() - t0) * 1000.0 >= budget_ms:
            break
    return x, (time.perf_counter() - t0) * 1000.0, iters


def solve_ista(A, b, lam, budget_ms=None, max_iter=5000):
    t0 = time.perf_counter()
    L_lip = float(np.linalg.norm(A, 2) ** 2) + 1e-12
    step = 1.0 / L_lip
    x = np.zeros(A.shape[1])
    iters = 0
    for k in range(max_iter):
        grad = A.T @ (A @ x - b)
        x = soft_thresh(x - step * grad, step * lam)
        iters = k + 1
        if budget_ms is not None and (time.perf_counter() - t0) * 1000.0 >= budget_ms:
            break
    return x, (time.perf_counter() - t0) * 1000.0, iters


def solve_subgradient(A, b, lam, budget_ms=None, max_iter=5000):
    t0 = time.perf_counter()
    L_lip = float(np.linalg.norm(A, 2) ** 2) + 1e-12
    x = np.zeros(A.shape[1])
    x_best = x.copy()
    best_obj = lasso_obj(A, b, x, lam)
    iters = 0
    for k in range(1, max_iter + 1):
        g = A.T @ (A @ x - b) + lam * np.sign(x)
        alpha = (0.5 / L_lip) / math.sqrt(k)
        x = x - alpha * g
        obj = lasso_obj(A, b, x, lam)
        if obj < best_obj:
            best_obj = obj
            x_best = x.copy()
        iters = k
        if budget_ms is not None and (time.perf_counter() - t0) * 1000.0 >= budget_ms:
            break
    return x_best, (time.perf_counter() - t0) * 1000.0, iters


def run_self_test():
    A, b, lam = generate_lasso(4101, m=40, n=60, rho=0.8)
    x1, _, _ = solve_drs_woodbury(A, b, lam, max_iter=1500)
    x2, _, _ = solve_fista(A, b, lam, max_iter=3000)
    f1, f2 = lasso_obj(A, b, x1, lam), lasso_obj(A, b, x2, lam)
    kkt1, kkt2 = kkt_residual(A, b, x1, lam), kkt_residual(A, b, x2, lam)
    assert abs(f1 - f2) < 1e-6 and kkt1 < 1e-6 and kkt2 < 1e-6, f"Mismatch: {f1} vs {f2}, KKT={kkt1},{kkt2}"
    print(f"SELF-TEST PASS: DRS(Woodbury) & FISTA converge to identical KKT-verified optimum ({f1:.6f}, KKT={kkt1:.2e}).")


def evaluate_regime(rho):
    methods = ["Douglas_Rachford", "FISTA", "ISTA", "Subgradient"]
    log_kkt = {m: [] for m in methods}
    raw_kkt = {m: [] for m in methods}
    iters_done = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}

    for seed in SEEDS:
        A, b, lam = generate_lasso(seed, m=90, n=120, rho=rho)
        for name, fn in [
            ("Douglas_Rachford", lambda: solve_drs_woodbury(A, b, lam, gamma=1.0, budget_ms=BUDGET_MS)),
            ("FISTA", lambda: solve_fista(A, b, lam, budget_ms=BUDGET_MS)),
            ("ISTA", lambda: solve_ista(A, b, lam, budget_ms=BUDGET_MS)),
            ("Subgradient", lambda: solve_subgradient(A, b, lam, budget_ms=BUDGET_MS)),
        ]:
            x_hat, dt, it = fn()
            res = max(kkt_residual(A, b, x_hat, lam), 1e-15)
            raw_kkt[name].append(res)
            log_kkt[name].append(math.log10(res))
            iters_done[name].append(it)
            times_ms[name].append(dt)

    summary = {}
    for m in methods:
        censored = sum(1 for v in raw_kkt[m] if v <= 1.01e-15)
        summary[m] = {
            "kkt_median": float(np.median(raw_kkt[m])),
            "log10_kkt_mean": float(np.mean(log_kkt[m])),
            "log10_kkt_std": float(np.std(log_kkt[m], ddof=1)),
            "iters_mean": float(np.mean(iters_done[m])),
            "runtime_ms_mean": float(np.mean(times_ms[m])),
            "floor_censored_seeds": int(censored),
            "per_seed_log10_kkt": [float(v) for v in log_kkt[m]],
        }
    tests = {}
    for base in ["FISTA", "ISTA", "Subgradient"]:
        md, sd, tv, sig = paired_ttest(log_kkt["Douglas_Rachford"], log_kkt[base])
        tests[f"Douglas_Rachford_vs_{base}"] = {
            "mean_log10_diff": md,
            "std_log10_diff": sd,
            "t_stat": tv,
            "df": len(SEEDS) - 1,
            "t_crit": T_CRIT,
            "significant_better": sig,
        }
    return {"summary": summary, "ttests": tests}


def make_plot(r_corr, r_iso, verdict_en, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=160)
    names = ["Douglas_Rachford", "FISTA", "ISTA", "Subgradient"]
    labels = ["Douglas-Rachford\n(Woodbury)", "FISTA\n(Nesterov)", "ISTA\n(Prox-GD)", "Subgradient\nDescent"]
    colors = ["#1b9e77", "#3b82f6", "#8b5cf6", "#dc2626"]
    for ax, res, title in [
        (axes[0], r_corr, f"Correlated Design (rho=0.92, {BUDGET_MS}ms Equal Budget)"),
        (axes[1], r_iso, f"Isotropic Design (rho=0.0, {BUDGET_MS}ms Equal Budget)"),
    ]:
        means = [res["summary"][m]["log10_kkt_mean"] for m in names]
        stds = [res["summary"][m]["log10_kkt_std"] for m in names]
        iters = [res["summary"][m]["iters_mean"] for m in names]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, edgecolor="#1e293b", linewidth=0.8)
        ax.axhline(0, color="#334155", linewidth=0.9)
        ax.set_ylabel("log10(KKT Optimality Residual) (lower is better)")
        ax.set_title(title, fontweight="bold", fontsize=10.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ymin, ymax = min(means) - max(stds) - 1.5, max(0.8, max(means) + max(stds) + 1.2)
        ax.set_ylim(ymin, ymax)
        for bar, mv, sv, it in zip(bars, means, stds, iters):
            y_pos = mv - sv - 0.55 if mv < 0 else mv + sv + 0.25
            ax.text(bar.get_x() + bar.get_width() / 2, y_pos, f"{mv:.2f}\n({it:.0f} it)",
                    ha="center", va="top" if mv < 0 else "bottom", fontsize=8.5, fontweight="bold", color="#0f172a")
    fig.suptitle(f"P15 LASSO Equal-Wall-Clock Benchmark (12 Seeds, KKT Residual) | Verdict: {verdict_en}", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    run_self_test()
    if args.self_test:
        return
    r_corr = evaluate_regime(rho=0.92)
    r_iso = evaluate_regime(rho=0.0)
    h1_pass = all(r_corr["ttests"][f"Douglas_Rachford_vs_{b}"]["significant_better"] for b in ["FISTA", "ISTA", "Subgradient"])
    h2_pass = all(r_iso["ttests"][f"Douglas_Rachford_vs_{b}"]["significant_better"] for b in ["FISTA", "ISTA", "Subgradient"])
    if h1_pass and h2_pass:
        verdict_zh, verdict_en = "成立", "SUPPORTED"
    elif h1_pass and not h2_pass:
        verdict_zh, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif r_corr["ttests"]["Douglas_Rachford_vs_ISTA"]["significant_better"]:
        verdict_zh, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_zh, verdict_en = "已否证", "FALSIFIED"

    out = {
        "project": "douglas-rachford-fista-ista-lasso-lab--gem41k8--p15",
        "seeds": SEEDS,
        "budget_ms": BUDGET_MS,
        "metric": "solver-independent KKT optimality residual ||x - prox(x - grad)||_inf",
        "hypothesis": "Under an equal 2.5ms wall-clock compute budget (including Woodbury m x m Cholesky cost), Douglas-Rachford Splitting achieves significantly lower log10 KKT optimality residuals than FISTA, ISTA, and Subgradient Descent on strongly correlated LASSO (rho=0.92).",
        "failure_criteria": "Falsified if DRS fails to beat ISTA on correlated LASSO; Conditionally Supported if DRS beats all baselines on correlated LASSO (rho=0.92) but FISTA/ISTA match or beat DRS on isotropic LASSO (rho=0.0).",
        "official_verdict_zh": verdict_zh,
        "official_verdict_en": verdict_en,
        "regime_correlated": r_corr,
        "regime_isotropic": r_iso,
    }
    base_dir = Path(__file__).resolve().parent
    (base_dir / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    make_plot(r_corr, r_iso, verdict_en, base_dir / "benchmark_plot.png")
    print(f"P15 Verdict: {verdict_zh} ({verdict_en})")
    for tag, r in [("Correlated rho=0.92", r_corr), ("Isotropic rho=0.0", r_iso)]:
        print(f"  [{tag}]")
        for m, st in r["summary"].items():
            print(f"    {m:18s}: log10KKT={st['log10_kkt_mean']:+.2f} +/- {st['log10_kkt_std']:.2f}, iters={st['iters_mean']:.0f}, {st['runtime_ms_mean']:.2f}ms, floor={st['floor_censored_seeds']}/12")
        for k, t in r["ttests"].items():
            print(f"    t-test {k}: diff={t['mean_log10_diff']:+.3f}, t={t['t_stat']:+.2f}, sig={t['significant_better']}")


if __name__ == "__main__":
    main()
