#!/usr/bin/env python3
"""
P13 Exploratory R&D Lab: RBF Kernel Approximation (Exact-KRR, Random-Fourier-Features, Nystrom-Uniform, Nystrom-KMeans)
Compares Test RMSE & Fit Time across Smooth-LowRank vs Rough-HighFreq nonlinear regression on 12 seeds (3301..3312).
"""
import argparse, json, math, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3301, 3313))
T_CRIT_11 = 2.201
N_TR = 900
N_TE = 400
M_FEAT = 80
LAM = 1e-2


def rbf_kernel(A: np.ndarray, B: np.ndarray, gamma: float) -> np.ndarray:
    sq = np.sum(A ** 2, axis=1, keepdims=True) + np.sum(B ** 2, axis=1)[None, :] - 2.0 * (A @ B.T)
    return np.exp(-gamma * np.maximum(sq, 0.0))


def kmeans_pp_landmarks(X: np.ndarray, m: int, rng: np.random.Generator, iters: int = 8) -> np.ndarray:
    n = X.shape[0]
    centers = [X[int(rng.integers(0, n))]]
    for _ in range(1, m):
        C = np.array(centers)
        d2 = np.min(np.sum((X[:, None, :] - C[None, :, :]) ** 2, axis=2), axis=1)
        probs = d2 / max(float(np.sum(d2)), 1e-12)
        centers.append(X[int(rng.choice(n, p=probs))])
    C = np.array(centers)
    for _ in range(iters):
        d2 = np.sum((X[:, None, :] - C[None, :, :]) ** 2, axis=2)
        labels = np.argmin(d2, axis=1)
        for j in range(m):
            mask = labels == j
            if np.any(mask):
                C[j] = np.mean(X[mask], axis=0)
    return C


def fit_predict_exact_krr(X_tr, y_tr, X_te, gamma):
    t0 = time.perf_counter()
    K_tr = rbf_kernel(X_tr, X_tr, gamma)
    alpha = np.linalg.solve(K_tr + LAM * np.eye(len(X_tr)), y_tr)
    dt = (time.perf_counter() - t0) * 1000.0
    pred = rbf_kernel(X_te, X_tr, gamma) @ alpha
    return pred, dt


def fit_predict_rff(X_tr, y_tr, X_te, gamma, m, rng):
    t0 = time.perf_counter()
    W = rng.normal(0.0, math.sqrt(2.0 * gamma), size=(X_tr.shape[1], m))
    b = rng.uniform(0.0, 2.0 * math.pi, size=m)
    scale = math.sqrt(2.0 / m)
    Z_tr = scale * np.cos(X_tr @ W + b)
    w = np.linalg.solve(Z_tr.T @ Z_tr + LAM * np.eye(m), Z_tr.T @ y_tr)
    dt = (time.perf_counter() - t0) * 1000.0
    Z_te = scale * np.cos(X_te @ W + b)
    return Z_te @ w, dt


def fit_predict_nystrom(X_tr, y_tr, X_te, gamma, m, rng, use_kmeans=False):
    t0 = time.perf_counter()
    if use_kmeans:
        L = kmeans_pp_landmarks(X_tr, m, rng)
    else:
        idx = rng.choice(len(X_tr), size=m, replace=False)
        L = X_tr[idx]
    K_mm = rbf_kernel(L, L, gamma) + 1e-6 * np.eye(m)
    eigvals, eigvecs = np.linalg.eigh(K_mm)
    eigvals = np.maximum(eigvals, 1e-8)
    K_mm_inv_sqrt = eigvecs @ np.diag(1.0 / np.sqrt(eigvals)) @ eigvecs.T
    Z_tr = rbf_kernel(X_tr, L, gamma) @ K_mm_inv_sqrt
    w = np.linalg.solve(Z_tr.T @ Z_tr + LAM * np.eye(m), Z_tr.T @ y_tr)
    dt = (time.perf_counter() - t0) * 1000.0
    Z_te = rbf_kernel(X_te, L, gamma) @ K_mm_inv_sqrt
    return Z_te @ w, dt


def generate_dataset(seed: int, regime: str):
    rng = np.random.default_rng(seed)
    n = N_TR + N_TE
    if regime == "smooth_lowrank":
        # Clustered 4D inputs + smooth RBF target (fast eigenvalue decay favors Nystrom)
        centers = rng.normal(0.0, 1.5, size=(5, 4))
        c_idx = rng.integers(0, 5, size=n)
        X = centers[c_idx] + rng.normal(0.0, 0.45, size=(n, 4))
        y = np.sin(X[:, 0] + 0.5 * X[:, 1]) + np.exp(-0.3 * np.sum(X ** 2, axis=1)) + rng.normal(0.0, 0.1, size=n)
        gamma = 0.25
    elif regime == "rough_highfreq":
        # Uniform 4D inputs + higher-frequency target (slower eigenvalue decay)
        X = rng.uniform(-2.0, 2.0, size=(n, 4))
        y = np.sin(2.0 * X[:, 0]) * np.cos(1.5 * X[:, 1]) + 0.6 * np.sin(1.8 * X[:, 2] - X[:, 3]) + rng.normal(0.0, 0.12, size=n)
        gamma = 0.60
    else:
        raise ValueError(regime)
    return X[:N_TR], y[:N_TR], X[N_TR:], y[N_TR:], gamma


def paired_t_test(a: list, b: list) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff))
    t_stat = mean_d / se if se > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 6),
        "sd_diff": round(sd_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(diff < 0.0)),
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    regimes = ["smooth_lowrank", "rough_highfreq"]
    methods = ["Exact-KRR", "RFF-m80", "Nystrom-Uniform-m80", "Nystrom-KMeans-m80"]
    raw = {r: {m: {"rmse": [], "ms": []} for m in methods} for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            X_tr, y_tr, X_te, y_te, gamma = generate_dataset(seed, regime)
            rng_rff = np.random.default_rng(seed * 10 + 1)
            rng_nu = np.random.default_rng(seed * 10 + 2)
            rng_nk = np.random.default_rng(seed * 10 + 3)

            outs = {
                "Exact-KRR": fit_predict_exact_krr(X_tr, y_tr, X_te, gamma),
                "RFF-m80": fit_predict_rff(X_tr, y_tr, X_te, gamma, M_FEAT, rng_rff),
                "Nystrom-Uniform-m80": fit_predict_nystrom(X_tr, y_tr, X_te, gamma, M_FEAT, rng_nu, False),
                "Nystrom-KMeans-m80": fit_predict_nystrom(X_tr, y_tr, X_te, gamma, M_FEAT, rng_nk, True),
            }
            for m, (pred, dt) in outs.items():
                raw[regime][m]["rmse"].append(float(np.sqrt(np.mean((pred - y_te) ** 2))))
                raw[regime][m]["ms"].append(dt)

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            rm = raw[r][m]["rmse"]
            ms = raw[r][m]["ms"]
            summary[r][m] = {
                "rmse_mean": round(float(np.mean(rm)), 5),
                "rmse_sd": round(float(np.std(rm, ddof=1)), 5),
                "fit_ms_mean": round(float(np.mean(ms)), 2),
            }

    tests = {
        "smooth_nystrom_u_vs_rff": paired_t_test(raw["smooth_lowrank"]["Nystrom-Uniform-m80"]["rmse"], raw["smooth_lowrank"]["RFF-m80"]["rmse"]),
        "smooth_nystrom_km_vs_rff": paired_t_test(raw["smooth_lowrank"]["Nystrom-KMeans-m80"]["rmse"], raw["smooth_lowrank"]["RFF-m80"]["rmse"]),
        "rough_nystrom_u_vs_rff": paired_t_test(raw["rough_highfreq"]["Nystrom-Uniform-m80"]["rmse"], raw["rough_highfreq"]["RFF-m80"]["rmse"]),
        "rough_nystrom_km_vs_rff": paired_t_test(raw["rough_highfreq"]["Nystrom-KMeans-m80"]["rmse"], raw["rough_highfreq"]["RFF-m80"]["rmse"]),
        "rough_nystrom_km_vs_u": paired_t_test(raw["rough_highfreq"]["Nystrom-KMeans-m80"]["rmse"], raw["rough_highfreq"]["Nystrom-Uniform-m80"]["rmse"]),
    }

    c1 = tests["smooth_nystrom_km_vs_rff"]["significant"] and tests["smooth_nystrom_km_vs_rff"]["mean_diff"] < 0
    c2 = tests["rough_nystrom_km_vs_rff"]["significant"] and tests["rough_nystrom_km_vs_rff"]["mean_diff"] < 0
    c3 = tests["rough_nystrom_km_vs_u"]["significant"] and tests["rough_nystrom_km_vs_u"]["mean_diff"] < 0

    if c1 and c2 and c3:
        verdict, verdict_en = "成立", "Supported"
    elif c1 and c2:
        verdict, verdict_en = "部分成立", "Partially Supported"
    elif c1:
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "random-fourier-nystrom-kernel-lab--gem33b2--p13",
        "seeds": SEEDS,
        "n_train": N_TR,
        "n_test": N_TE,
        "m_features": M_FEAT,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_smooth_nystrom_km_beats_rff": c1,
            "c2_rough_nystrom_km_beats_rff": c2,
            "c3_rough_nystrom_km_beats_uniform": c3,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    methods = ["Exact-KRR", "RFF-m80", "Nystrom-Uniform-m80", "Nystrom-KMeans-m80"]
    short = ["Exact\nKRR", "RFF\n(m=80)", "Nystrom\nUniform", "Nystrom\nKMeans"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=150)
    panels = [
        ("smooth_lowrank", "Smooth Clustered Low-Rank (gamma=0.25)"),
        ("rough_highfreq", "Rough Uniform High-Freq (gamma=0.60)"),
    ]
    for ax, (reg, title) in zip(axes, panels):
        means = np.array([res["summary"][reg][m]["rmse_mean"] for m in methods])
        sds = np.array([res["summary"][reg][m]["rmse_sd"] for m in methods])
        lower = np.minimum(means, sds)
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=[lower, sds], capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        top_y = float(np.max(means + sds))
        ax.set_ylim(0, top_y * 1.26)
        ax.set_xticks(x)
        ax.set_xticklabels(short, fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
        ax.set_ylabel("Test RMSE (lower=better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val, sd = means[idx], sds[idx]
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.03, f"{val:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P13 RBF Kernel Approximation (N=900, m=80, 12 Seeds) | Verdict: {res['verdict_en']}", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    rng = np.random.default_rng(11)
    X = rng.normal(0, 1, size=(40, 2))
    K = rbf_kernel(X, X, 0.5)
    assert np.allclose(np.diag(K), 1.0) and np.allclose(K, K.T)
    X_tr, y_tr, X_te, y_te, g = generate_dataset(3301, "smooth_lowrank")
    p_ex, _ = fit_predict_exact_krr(X_tr[:150], y_tr[:150], X_te[:50], g)
    assert float(np.sqrt(np.mean((p_ex - y_te[:50]) ** 2))) < 0.35
    print("P13 self-test: 2/2 PASSED")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    out_dir = os.path.dirname(os.path.abspath(__file__))
    res = run_benchmark()
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(out_dir, "benchmark_plot.png"))
    print(json.dumps({"verdict": res["verdict"], "criteria": res["criteria"], "paired_t_tests": res["paired_t_tests"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
