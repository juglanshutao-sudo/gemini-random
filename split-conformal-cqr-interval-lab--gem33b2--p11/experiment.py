#!/usr/bin/env python3
"""
P11 Exploratory R&D Lab: Conformal Prediction Intervals under Heteroscedasticity
Compares Gaussian-Parametric-90, Split-Conformal-OLS, Locally-Weighted-Conformal, and CQR (Conformalized Quantile Regression)
across Homoscedastic Gaussian vs Heteroscedastic Gaussian regimes on 12 seeds (3301..3312).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3301, 3313))
T_CRIT_11 = 2.201
ALPHA = 0.10  # Target 90% coverage


def add_intercept(X: np.ndarray) -> np.ndarray:
    return np.hstack([np.ones((X.shape[0], 1)), X])


def fit_ols(X: np.ndarray, y: np.ndarray, reg: float = 1e-6) -> np.ndarray:
    Xb = add_intercept(X)
    return np.linalg.solve(Xb.T @ Xb + reg * np.eye(Xb.shape[1]), Xb.T @ y)


def fit_quantile_irls(X: np.ndarray, y: np.ndarray, tau: float, eps: float = 1e-4, max_iter: int = 100) -> np.ndarray:
    Xb = add_intercept(X)
    beta = fit_ols(X, y)
    beta[0] += float(np.quantile(y - Xb @ beta, tau))
    reg = 1e-6 * np.eye(Xb.shape[1])
    for _ in range(max_iter):
        r = y - Xb @ beta
        w = 0.5 / np.maximum(np.abs(r), eps)
        z = y + (tau - 0.5) / w
        Xw = Xb * w[:, None]
        bn = np.linalg.solve(Xw.T @ Xb + reg, Xw.T @ z)
        if np.linalg.norm(bn - beta) < 1e-5:
            beta = bn
            break
        beta = bn
    return beta


def conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    n = len(scores)
    k = min(n, math.ceil((1.0 - alpha) * (n + 1)))
    return float(np.sort(scores)[k - 1])


def generate_data(seed: int, regime: str, n_tr: int = 240, n_cal: int = 160, n_te: int = 500):
    rng = np.random.default_rng(seed)
    n = n_tr + n_cal + n_te
    X = rng.uniform(-2.0, 2.0, size=(n, 2))
    signal = 1.0 + 1.8 * X[:, 0] - 0.9 * X[:, 1]
    if regime == "homoscedastic":
        noise = rng.normal(0.0, 1.0, size=n)
    elif regime == "heteroscedastic":
        scale = 0.25 + 1.2 * (np.abs(X[:, 0]) ** 1.5)
        noise = scale * rng.normal(0.0, 1.0, size=n)
    else:
        raise ValueError(regime)
    y = signal + noise
    return (
        X[:n_tr], y[:n_tr],
        X[n_tr : n_tr + n_cal], y[n_tr : n_tr + n_cal],
        X[n_tr + n_cal :], y[n_tr + n_cal :],
    )


def paired_t_test(a: list, b: list, lower_is_better: bool = True) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff))
    t_stat = mean_d / se if se > 1e-12 else 0.0
    wins = int(np.sum(diff < 0.0)) if lower_is_better else int(np.sum(diff > 0.0))
    return {
        "mean_diff": round(mean_d, 5),
        "sd_diff": round(sd_d, 5),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins": wins,
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    regimes = ["homoscedastic", "heteroscedastic"]
    methods = ["Gaussian-Parametric", "Split-Conformal-OLS", "Locally-Weighted-CP", "CQR-Quantile"]
    raw = {r: {m: {"cov": [], "tail_cov": [], "width": []} for m in methods} for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            X_tr, y_tr, X_cal, y_cal, X_te, y_te = generate_data(seed, regime)
            # Basis with |x0| so linear quantile/scale models can capture heteroscedasticity
            def phi(X):
                return np.column_stack([X, np.abs(X[:, 0]), X[:, 0] ** 2])

            P_tr, P_cal, P_te = phi(X_tr), phi(X_cal), phi(X_te)
            Pb_tr, Pb_cal, Pb_te = add_intercept(P_tr), add_intercept(P_cal), add_intercept(P_te)

            # 1. Gaussian Parametric (OLS on tr+cal for fair sample budget, residual SD * 1.6449)
            P_all = np.vstack([P_tr, P_cal])
            y_all = np.concatenate([y_tr, y_cal])
            b_all = fit_ols(P_all, y_all)
            sd_hat = float(np.std(y_all - add_intercept(P_all) @ b_all, ddof=P_all.shape[1] + 1))
            mu_all = Pb_te @ b_all
            lo_g, hi_g = mu_all - 1.64485 * sd_hat, mu_all + 1.64485 * sd_hat

            # 2. Split Conformal OLS
            b_tr = fit_ols(P_tr, y_tr)
            cal_res = np.abs(y_cal - Pb_cal @ b_tr)
            q_sc = conformal_quantile(cal_res, ALPHA)
            mu_te = Pb_te @ b_tr
            lo_sc, hi_sc = mu_te - q_sc, mu_te + q_sc

            # 3. Locally-Weighted Conformal (predict log|r| via OLS)
            tr_abs_r = np.abs(y_tr - Pb_tr @ b_tr) + 1e-2
            b_sig = fit_ols(P_tr, np.log(tr_abs_r))
            sig_cal = np.exp(np.clip(Pb_cal @ b_sig, -3.0, 3.0))
            sig_te = np.exp(np.clip(Pb_te @ b_sig, -3.0, 3.0))
            q_lw = conformal_quantile(cal_res / sig_cal, ALPHA)
            lo_lw, hi_lw = mu_te - q_lw * sig_te, mu_te + q_lw * sig_te

            # 4. CQR (Romano et al. 2019)
            b_lo = fit_quantile_irls(P_tr, y_tr, ALPHA / 2.0)
            b_hi = fit_quantile_irls(P_tr, y_tr, 1.0 - ALPHA / 2.0)
            cal_lo, cal_hi = Pb_cal @ b_lo, Pb_cal @ b_hi
            cqr_scores = np.maximum(cal_lo - y_cal, y_cal - cal_hi)
            q_cqr = conformal_quantile(cqr_scores, ALPHA)
            lo_cqr, hi_cqr = (Pb_te @ b_lo) - q_cqr, (Pb_te @ b_hi) + q_cqr

            tail_mask = np.abs(X_te[:, 0]) > 1.4  # High-variance tail region
            intervals = {
                "Gaussian-Parametric": (lo_g, hi_g),
                "Split-Conformal-OLS": (lo_sc, hi_sc),
                "Locally-Weighted-CP": (lo_lw, hi_lw),
                "CQR-Quantile": (lo_cqr, hi_cqr),
            }
            for m, (lo, hi) in intervals.items():
                covered = (y_te >= lo) & (y_te <= hi)
                raw[regime][m]["cov"].append(float(np.mean(covered)))
                raw[regime][m]["tail_cov"].append(float(np.mean(covered[tail_mask])))
                raw[regime][m]["width"].append(float(np.mean(hi - lo)))

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            summary[r][m] = {
                "cov_mean": round(float(np.mean(raw[r][m]["cov"])), 4),
                "tail_cov_mean": round(float(np.mean(raw[r][m]["tail_cov"])), 4),
                "tail_cov_sd": round(float(np.std(raw[r][m]["tail_cov"], ddof=1)), 4),
                "width_mean": round(float(np.mean(raw[r][m]["width"])), 4),
                "width_sd": round(float(np.std(raw[r][m]["width"], ddof=1)), 4),
            }

    tests = {
        "hetero_cqr_vs_sc_width": paired_t_test(raw["heteroscedastic"]["CQR-Quantile"]["width"], raw["heteroscedastic"]["Split-Conformal-OLS"]["width"], True),
        "hetero_lw_vs_sc_width": paired_t_test(raw["heteroscedastic"]["Locally-Weighted-CP"]["width"], raw["heteroscedastic"]["Split-Conformal-OLS"]["width"], True),
        "hetero_cqr_vs_sc_tailcov": paired_t_test(raw["heteroscedastic"]["CQR-Quantile"]["tail_cov"], raw["heteroscedastic"]["Split-Conformal-OLS"]["tail_cov"], False),
        "homo_cqr_vs_sc_width": paired_t_test(raw["homoscedastic"]["CQR-Quantile"]["width"], raw["homoscedastic"]["Split-Conformal-OLS"]["width"], True),
    }

    # Falsifiable Hypothesis H1: Under heteroscedasticity, CQR & Locally-Weighted-CP achieve significantly narrower intervals
    # AND significantly higher high-variance tail coverage than Split-Conformal-OLS while maintaining >=88% marginal coverage.
    c1 = tests["hetero_cqr_vs_sc_width"]["significant"] and tests["hetero_cqr_vs_sc_width"]["mean_diff"] < 0
    c2 = tests["hetero_cqr_vs_sc_tailcov"]["significant"] and tests["hetero_cqr_vs_sc_tailcov"]["mean_diff"] > 0
    c3 = summary["heteroscedastic"]["CQR-Quantile"]["cov_mean"] >= 0.88 and summary["homoscedastic"]["CQR-Quantile"]["cov_mean"] >= 0.88

    if c1 and c2 and c3:
        verdict, verdict_en = "成立", "Supported"
    elif (c1 or c2) and c3:
        verdict, verdict_en = "部分成立", "Partially Supported"
    elif c1 and c2:
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "split-conformal-cqr-interval-lab--gem33b2--p11",
        "seeds": SEEDS,
        "alpha": ALPHA,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_hetero_cqr_narrower_than_sc": c1,
            "c2_hetero_cqr_higher_tail_cov_than_sc": c2,
            "c3_marginal_cov_ge_88pct_both_regimes": c3,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    methods = ["Gaussian-Parametric", "Split-Conformal-OLS", "Locally-Weighted-CP", "CQR-Quantile"]
    short = ["Gauss\nParam", "Split-CP\n(OLS)", "Local-Wtd\nCP", "CQR\n(Quantile)"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=150)
    panels = [
        ("homoscedastic", "width", "Homoscedastic: Mean Width", "Interval Width (lower=sharper)"),
        ("heteroscedastic", "width", "Heteroscedastic: Mean Width", "Interval Width (lower=sharper)"),
        ("heteroscedastic", "tail_cov", "Heteroscedastic: Tail Coverage (|x0|>1.4)", "Tail Coverage (target=0.90)"),
    ]
    for ax, (reg, met, title, yl) in zip(axes, panels):
        means = np.array([res["summary"][reg][m][f"{met}_mean"] for m in methods])
        sds = np.array([res["summary"][reg][m][f"{met}_sd"] for m in methods])
        lower = np.minimum(means, sds)
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=[lower, sds], capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        top_y = float(np.max(means + sds))
        if met == "tail_cov":
            ax.axhline(0.90, color="#dc2626", linestyle="--", linewidth=1.2, label="Target 90%")
            top_y = max(top_y, 0.95)
        ax.set_ylim(0, top_y * 1.26)
        ax.set_xticks(x)
        ax.set_xticklabels(short, fontsize=9)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=8)
        ax.set_ylabel(yl, fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val, sd = means[idx], sds[idx]
            lbl = f"{val*100:.1f}%" if met == "tail_cov" else f"{val:.2f}"
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.03, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"P11 Conformal Prediction Intervals (12 Seeds, alpha=0.10) | Verdict: {res['verdict_en']}", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    q = conformal_quantile(np.arange(1.0, 101.0), 0.10)
    assert q == 91.0, f"Expected finite-sample conformal quantile 91.0, got {q}"
    X_tr, y_tr, _, _, X_te, _ = generate_data(3301, "heteroscedastic")
    b_lo = fit_quantile_irls(X_tr, y_tr, 0.05)
    b_hi = fit_quantile_irls(X_tr, y_tr, 0.95)
    assert float(np.mean(add_intercept(X_te) @ b_hi > add_intercept(X_te) @ b_lo)) > 0.98
    print("P11 self-test: 2/2 PASSED")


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
