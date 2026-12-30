#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 50 P15 - V3): True K-Medoids PAM (BUILD+SWAP) vs K-Means++, GMM-EM & K-Medians."""
import argparse, itertools, json, math, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5001, 5013))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def generate_clusters(regime, seed, n_per=90):
    rng = np.random.default_rng(seed)
    true_c = np.array([[0.0, 0.0], [5.0, 0.0], [2.5, 4.33]])
    pts = []
    for c in true_c:
        if regime == "R1_Outlier_10pct":
            clean = c + rng.normal(0.0, 0.85, size=(int(n_per * 0.9), 2))
            out = rng.uniform(-35.0, 35.0, size=(n_per - len(clean), 2))
            pts.append(np.vstack([clean, out]))
        elif regime == "R2_Clean_Gaussian":
            pts.append(c + rng.normal(0.0, 0.9, size=(n_per, 2)))
        elif regime == "R3_HeavyTail_Laplace":
            pts.append(c + rng.laplace(0.0, 0.75, size=(n_per, 2)))
        else:
            raise ValueError(regime)
    X = np.vstack(pts)
    rng.shuffle(X)
    return X, true_c

def center_rmse(est_c, true_c):
    best = 1e18
    for perm in itertools.permutations(range(len(true_c))):
        d = est_c[list(perm)] - true_c
        val = float(np.sqrt(np.mean(np.sum(d * d, axis=1))))
        if val < best:
            best = val
    return best

def pairwise_l2(X):
    diff = X[:, None, :] - X[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=2))

def init_kmeanspp(X, k, rng):
    idx = [int(rng.integers(0, len(X)))]
    for _ in range(1, k):
        d2 = np.min(np.sum((X[:, None, :] - X[idx][None, :, :]) ** 2, axis=2), axis=1)
        probs = d2 / max(float(np.sum(d2)), 1e-12)
        idx.append(int(rng.choice(len(X), p=probs)))
    return np.array(idx)

def fit_kmedoids_pam(X, k=3):
    """True Kaufman & Rousseeuw (1990) PAM: deterministic BUILD + global SWAP."""
    n = len(X)
    D = pairwise_l2(X)
    # BUILD phase
    medoids = [int(np.argmin(np.sum(D, axis=1)))]
    best_d = D[:, medoids[0]].copy()
    while len(medoids) < k:
        gains = np.sum(np.maximum(0.0, best_d[:, None] - D), axis=0)
        for m in medoids:
            gains[m] = -1.0
        nxt = int(np.argmax(gains))
        medoids.append(nxt)
        best_d = np.minimum(best_d, D[:, nxt])
    medoids = np.array(medoids, dtype=int)
    # SWAP phase
    cur_cost = float(np.sum(np.min(D[:, medoids], axis=1)))
    for _ in range(30):
        best_swap = None
        best_cost = cur_cost - 1e-9
        med_set = set(medoids.tolist())
        for mi in range(k):
            other_m = np.delete(medoids, mi)
            d_other = np.min(D[:, other_m], axis=1)
            for cand in range(n):
                if cand in med_set:
                    continue
                cost = float(np.sum(np.minimum(d_other, D[:, cand])))
                if cost < best_cost:
                    best_cost = cost
                    best_swap = (mi, cand)
        if best_swap is None:
            break
        medoids[best_swap[0]] = best_swap[1]
        cur_cost = best_cost
    return X[medoids]

def fit_kmeans(X, k=3, seed=0):
    rng = np.random.default_rng(seed)
    best_c, best_inertia = None, 1e18
    for _ in range(5):
        c = X[init_kmeanspp(X, k, rng)].copy()
        for _ in range(40):
            d2 = np.sum((X[:, None, :] - c[None, :, :]) ** 2, axis=2)
            lbl = np.argmin(d2, axis=1)
            nc = c.copy()
            for j in range(k):
                m = X[lbl == j]
                if len(m):
                    nc[j] = np.mean(m, axis=0)
            if np.allclose(nc, c, atol=1e-6):
                break
            c = nc
        inertia = float(np.sum(np.min(np.sum((X[:, None, :] - c[None, :, :]) ** 2, axis=2), axis=1)))
        if inertia < best_inertia:
            best_inertia = inertia; best_c = c.copy()
    return best_c

def fit_kmedians(X, k=3, seed=0):
    rng = np.random.default_rng(seed)
    best_c, best_cost = None, 1e18
    for _ in range(5):
        # Uniform random seeding (not outlier-hijacked D^2)
        c = X[rng.choice(len(X), size=k, replace=False)].copy()
        for _ in range(40):
            d1 = np.sum(np.abs(X[:, None, :] - c[None, :, :]), axis=2)
            lbl = np.argmin(d1, axis=1)
            nc = c.copy()
            for j in range(k):
                m = X[lbl == j]
                if len(m):
                    nc[j] = np.median(m, axis=0)
            if np.allclose(nc, c, atol=1e-6):
                break
            c = nc
        cost = float(np.sum(np.min(np.sum(np.abs(X[:, None, :] - c[None, :, :]), axis=2), axis=1)))
        if cost < best_cost:
            best_cost = cost; best_c = c.copy()
    return best_c

def fit_gmm_em(X, k=3, seed=0):
    rng = np.random.default_rng(seed)
    n, d = X.shape
    best_mu, best_ll = None, -1e18
    for _ in range(5):
        mu = X[rng.choice(n, size=k, replace=False)].copy()
        cov = np.array([np.eye(d) * 2.0 for _ in range(k)])
        pi = np.ones(k) / k
        for _ in range(50):
            log_resp = np.zeros((n, k))
            for j in range(k):
                diff = X - mu[j]
                c_reg = cov[j] + 1e-4 * np.eye(d)
                sign, logdet = np.linalg.slogdet(c_reg)
                inv = np.linalg.inv(c_reg)
                maha = np.sum((diff @ inv) * diff, axis=1)
                log_resp[:, j] = math.log(max(pi[j], 1e-12)) - 0.5 * (d * math.log(2 * math.pi) + logdet + maha)
            mx = np.max(log_resp, axis=1, keepdims=True)
            resp = np.exp(log_resp - mx)
            resp /= np.sum(resp, axis=1, keepdims=True)
            nk = np.sum(resp, axis=0) + 1e-9
            pi = nk / n
            mu = (resp.T @ X) / nk[:, None]
            for j in range(k):
                diff = X - mu[j]
                cov[j] = ((diff.T * resp[:, j]) @ diff) / nk[j] + 1e-4 * np.eye(d)
        ll = float(np.sum(mx[:, 0] + np.log(np.sum(np.exp(log_resp - mx), axis=1))))
        if ll > best_ll:
            best_ll = ll; best_mu = mu.copy()
    return best_mu

def run_all():
    regimes = ["R1_Outlier_10pct", "R2_Clean_Gaussian", "R3_HeavyTail_Laplace"]
    methods = {
        "K-Medoids (PAM)": lambda X, s: fit_kmedoids_pam(X, 3),
        "K-Means++": lambda X, s: fit_kmeans(X, 3, s),
        "GMM-EM": lambda X, s: fit_gmm_em(X, 3, s),
        "K-Medians": lambda X, s: fit_kmedians(X, 3, s),
    }
    summary = {}
    floor_censored = 0
    for reg in regimes:
        per_m = {m: {"rmse": [], "ms": []} for m in methods}
        for s in SEEDS:
            X, true_c = generate_clusters(reg, s)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                est = fn(X, s + 99)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                r = center_rmse(est, true_c)
                if r <= 1e-12:
                    floor_censored += 1
                per_m[m]["rmse"].append(r)
                per_m[m]["ms"].append(dt_ms)
        summary[reg] = {
            m: {
                "mean_rmse": round(float(np.mean(v["rmse"])), 4),
                "std_rmse": round(float(np.std(v["rmse"], ddof=1)), 4),
                "mean_ms": round(float(np.mean(v["ms"])), 2),
                "raw_rmse": v["rmse"],
            } for m, v in per_m.items()
        }
        summary[reg]["t_pam_vs_kmeans"] = round(paired_t(per_m["K-Medoids (PAM)"]["rmse"], per_m["K-Means++"]["rmse"]), 3)
        summary[reg]["t_pam_vs_gmm"] = round(paired_t(per_m["K-Medoids (PAM)"]["rmse"], per_m["GMM-EM"]["rmse"]), 3)
        summary[reg]["t_pam_vs_kmed"] = round(paired_t(per_m["K-Medoids (PAM)"]["rmse"], per_m["K-Medians"]["rmse"]), 3)

    r1 = summary["R1_Outlier_10pct"]; r2 = summary["R2_Clean_Gaussian"]; r3 = summary["R3_HeavyTail_Laplace"]
    r1_beats_km = (r1["t_pam_vs_kmeans"] < -T_CRIT)
    r1_beats_gmm = (r1["t_pam_vs_gmm"] < -T_CRIT)
    r2_km_wins = (r2["t_pam_vs_kmeans"] > T_CRIT)
    if r1_beats_km and r1_beats_gmm and r2_km_wins:
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_beats_km:
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw_rmse"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {
        "project": "kmedoids-pam-vs-kmeans-gmm-median-cluster-lab--gem50v2--p15",
        "version": "V3",
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit_95": T_CRIT,
        "verdict": verdict,
        "floor_censored_count": floor_censored,
        "checks": {"r1_beats_km": r1_beats_km, "r1_beats_gmm": r1_beats_gmm, "r2_km_wins": r2_km_wins},
        "regimes": clean,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#ef4444", "#f59e0b", "#10b981"]
    m_names = list(methods.keys())
    for ax, reg in zip(axes, regimes):
        vals = [clean[reg][m]["mean_rmse"] for m in m_names]
        errs = [clean[reg][m]["std_rmse"] for m in m_names]
        bars = ax.bar(range(len(m_names)), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(len(m_names)))
        ax.set_xticklabels(["K-Medoids\n(PAM)", "K-Means++", "GMM-EM", "K-Medians"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold")
        ax.set_ylabel("Center Recovery RMSE")
        ax.grid(axis="y", alpha=0.3)
        ymax = max(vals[i] + errs[i] for i in range(len(vals)))
        ax.set_ylim(0, max(0.3, ymax * 1.25))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + ymax * 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 50 P15 (V3 True BUILD+SWAP): K-Medoids PAM vs K-Means++, GMM & K-Medians — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print("P15_V3:", verdict, out["checks"])
    for reg in regimes:
        print(" ", reg, {m: clean[reg][m]["mean_rmse"] for m in m_names}, "t_km=", clean[reg]["t_pam_vs_kmeans"], "t_gmm=", clean[reg]["t_pam_vs_gmm"], "t_kmed=", clean[reg]["t_pam_vs_kmed"])

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    run_all()
