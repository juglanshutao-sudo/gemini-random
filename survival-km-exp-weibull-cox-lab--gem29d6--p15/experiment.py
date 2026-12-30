#!/usr/bin/env python3
"""Exploratory R&D Lab P15 (Batch 29): Right-Censored Survival Analysis Benchmark (12 Seeds).

Compares 4 survival estimators on right-censored data (N=240, 67%/33% train/test split, zero leakage):
  - KaplanMeier (non-parametric product-limit marginal survival curve)
  - Exp_MLE (parametric constant-hazard exponential regression)
  - Weibull_AFT (parametric Weibull proportional-hazards / AFT MLE with shape k)
  - Cox_PH (semi-parametric Cox partial-likelihood Newton-Raphson + Breslow baseline)

Regimes:
  - weibull_ph: Weibull increasing hazard (shape k=2.2) with covariate log-hazard beta=[1.2, -0.8]
  - homogeneous_mixture: zero covariate effect (beta=[0,0]), bimodal mixture survival times (non-Weibull)

Preregistered Hypotheses:
  H1 (Weibull PH Discrimination): Cox_PH and Weibull_AFT achieve C-index >= 0.72 and beat KaplanMeier.
  H2 (Weibull PH Calibration): Weibull_AFT achieves lower survival Brier score than constant-hazard Exp_MLE.
  H3 (Mixture Misspecification): Weibull_AFT achieves lower Brier score than KaplanMeier on homogeneous_mixture.
"""
import argparse, json, math
from pathlib import Path
import numpy as np

SEEDS = list(range(2901, 2913))
N_TOTAL = 240
N_TRAIN = 160


def gen_survival(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, (N_TOTAL, 2))
    if regime == "weibull_ph":
        beta = np.array([1.2, -0.8])
        lin = X @ beta
        u = rng.uniform(1e-6, 1.0 - 1e-6, N_TOTAL)
        k = 2.2
        # S(t|x) = exp(-(t/scale)^k * exp(lin)) => T = scale * (-log(u) * exp(-lin))^(1/k)
        T_true = 2.0 * ((-np.log(u)) * np.exp(-lin)) ** (1.0 / k)
        C = rng.exponential(scale=4.2, size=N_TOTAL)
    else:
        # Bimodal mixture (early failure around 0.4 + late failure around 4.5), independent of X
        comp = rng.random(N_TOTAL) < 0.5
        T_true = np.where(comp, rng.gamma(6.0, 0.07, N_TOTAL), rng.gamma(18.0, 0.25, N_TOTAL))
        C = rng.exponential(scale=7.5, size=N_TOTAL)
    time_obs = np.minimum(T_true, C)
    event = (T_true <= C).astype(int)
    return (X[:N_TRAIN], time_obs[:N_TRAIN], event[:N_TRAIN]), (X[N_TRAIN:], time_obs[N_TRAIN:], event[N_TRAIN:], T_true[N_TRAIN:])


def fit_km(t: np.ndarray, e: np.ndarray):
    uniq = np.sort(np.unique(t[e == 1]))
    S = 1.0
    times, survs = [0.0], [1.0]
    for ti in uniq:
        at_risk = np.sum(t >= ti)
        d = np.sum((t == ti) & (e == 1))
        if at_risk > 0:
            S *= (1.0 - d / at_risk)
        times.append(float(ti))
        survs.append(float(S))
    return np.array(times), np.array(survs)


def predict_km(km_t, km_s, X_te, t_eval):
    idx = np.searchsorted(km_t, t_eval, side="right") - 1
    idx = np.clip(idx, 0, len(km_s) - 1)
    s_val = km_s[idx]
    return np.full(len(X_te), s_val), np.zeros(len(X_te))  # constant risk -> C-index = 0.5


def fit_weibull_mle(X: np.ndarray, t: np.ndarray, e: np.ndarray, fix_k1: bool = False):
    # Maximize log L(a, k, beta) where h(t|x) = k * t^(k-1) * exp(a + x@beta)
    # Using damped Newton / gradient ascent on (a, log_k, beta)
    p = X.shape[1]
    a = 0.0
    log_k = 0.0
    beta = np.zeros(p)
    lr = 0.05
    t_safe = np.maximum(t, 1e-6)
    log_t = np.log(t_safe)
    for _ in range(300):
        k = 1.0 if fix_k1 else math.exp(np.clip(log_k, -2.0, 2.0))
        eta = np.clip(a + X @ beta, -10.0, 10.0)
        tk = np.power(t_safe, k)
        haz_int = tk * np.exp(eta)
        ga = np.sum(e - haz_int) / len(t)
        gb = (X.T @ (e - haz_int) - 0.02 * beta) / len(t)
        a += lr * ga
        beta += lr * gb
        if not fix_k1:
            gk = np.sum(e * (1.0 + k * log_t) - haz_int * k * log_t) / len(t)
            log_k = float(np.clip(log_k + 0.5 * lr * gk, -1.5, 1.8))
    return a, (1.0 if fix_k1 else math.exp(log_k)), beta


def predict_weibull(params, X_te, t_eval):
    a, k, beta = params
    eta = np.clip(a + X_te @ beta, -10.0, 10.0)
    surv = np.exp(-(max(t_eval, 1e-6) ** k) * np.exp(eta))
    return surv, eta


def fit_cox_ph(X: np.ndarray, t: np.ndarray, e: np.ndarray):
    # Partial likelihood Newton-Raphson with tiny L2 ridge for stability
    order = np.argsort(-t)
    Xo, to, eo = X[order], t[order], e[order]
    p = X.shape[1]
    beta = np.zeros(p)
    for _ in range(25):
        eta = np.clip(Xo @ beta, -10.0, 10.0)
        exp_e = np.exp(eta)
        s0 = np.cumsum(exp_e)
        s1 = np.cumsum(exp_e[:, None] * Xo, axis=0)
        grad = np.zeros(p)
        hess = np.eye(p) * 1e-3
        for i in range(len(to)):
            if eo[i] == 1:
                mu = s1[i] / s0[i]
                grad += Xo[i] - mu
                # Exact second moment at risk set 0..i
                w = exp_e[: i + 1] / s0[i]
                diff = Xo[: i + 1] - mu
                hess += (diff * w[:, None]).T @ diff
        step = np.linalg.solve(hess, grad)
        beta += step
        if np.linalg.norm(step) < 1e-6:
            break
    # Breslow cumulative baseline hazard H0(t)
    uniq = np.sort(np.unique(t[e == 1]))
    exp_all = np.exp(np.clip(X @ beta, -10.0, 10.0))
    H0_t, H0_v = [0.0], [0.0]
    acc = 0.0
    for ti in uniq:
        d = np.sum((t == ti) & (e == 1))
        denom = np.sum(exp_all[t >= ti])
        if denom > 0:
            acc += d / denom
        H0_t.append(float(ti))
        H0_v.append(float(acc))
    return beta, np.array(H0_t), np.array(H0_v)


def predict_cox(model, X_te, t_eval):
    beta, H0_t, H0_v = model
    idx = np.clip(np.searchsorted(H0_t, t_eval, side="right") - 1, 0, len(H0_v) - 1)
    h0 = H0_v[idx]
    eta = np.clip(X_te @ beta, -10.0, 10.0)
    surv = np.exp(-h0 * np.exp(eta))
    return surv, eta


def c_index(t_true: np.ndarray, risk: np.ndarray) -> float:
    conc, total = 0.0, 0
    n = len(t_true)
    for i in range(n):
        for j in range(i + 1, n):
            if t_true[i] == t_true[j]:
                continue
            total += 1
            if (t_true[i] < t_true[j] and risk[i] > risk[j]) or (t_true[j] < t_true[i] and risk[j] > risk[i]):
                conc += 1.0
            elif risk[i] == risk[j]:
                conc += 0.5
    return conc / max(total, 1)


def run_benchmark(out_dir: Path):
    methods = ("KaplanMeier", "Exp_MLE", "Weibull_AFT", "Cox_PH")
    res = {reg: {m: {"cidx": [], "brier": []} for m in methods} for reg in ("weibull_ph", "homogeneous_mixture")}
    for seed in SEEDS:
        for reg in ("weibull_ph", "homogeneous_mixture"):
            (Xtr, ttr, etr), (Xte, tte, ete, Ttrue_te) = gen_survival(reg, seed * 37 + (0 if reg == "weibull_ph" else 13))
            # Evaluate Brier score across 3 quantile horizons on true uncensored test times
            t_grid = np.quantile(Ttrue_te, [0.25, 0.50, 0.75])

            km_m = fit_km(ttr, etr)
            exp_m = fit_weibull_mle(Xtr, ttr, etr, fix_k1=True)
            weib_m = fit_weibull_mle(Xtr, ttr, etr, fix_k1=False)
            cox_m = fit_cox_ph(Xtr, ttr, etr)

            preds = {
                "KaplanMeier": lambda te: predict_km(*km_m, Xte, te),
                "Exp_MLE": lambda te: predict_weibull(exp_m, Xte, te),
                "Weibull_AFT": lambda te: predict_weibull(weib_m, Xte, te),
                "Cox_PH": lambda te: predict_cox(cox_m, Xte, te),
            }
            for name, pfn in preds.items():
                briers = []
                risk_ref = None
                for te in t_grid:
                    s_hat, risk = pfn(float(te))
                    risk_ref = risk
                    y_alive = (Ttrue_te > te).astype(float)
                    briers.append(float(np.mean((s_hat - y_alive) ** 2)))
                res[reg][name]["brier"].append(float(np.mean(briers)))
                res[reg][name]["cidx"].append(c_index(Ttrue_te, risk_ref))

    summary = {
        reg: {
            m: {
                "cindex_mean": round(float(np.mean(res[reg][m]["cidx"])), 4),
                "cindex_std": round(float(np.std(res[reg][m]["cidx"], ddof=1)), 4),
                "brier_mean": round(float(np.mean(res[reg][m]["brier"])), 4),
                "brier_std": round(float(np.std(res[reg][m]["brier"], ddof=1)), 4),
            }
            for m in methods
        }
        for reg in ("weibull_ph", "homogeneous_mixture")
    }

    h1 = (summary["weibull_ph"]["Cox_PH"]["cindex_mean"] >= 0.72
          and summary["weibull_ph"]["Weibull_AFT"]["cindex_mean"] >= 0.72
          and summary["weibull_ph"]["Cox_PH"]["cindex_mean"] > summary["weibull_ph"]["KaplanMeier"]["cindex_mean"])
    h2 = summary["weibull_ph"]["Weibull_AFT"]["brier_mean"] < summary["weibull_ph"]["Exp_MLE"]["brier_mean"]
    h3 = summary["homogeneous_mixture"]["Weibull_AFT"]["brier_mean"] < summary["homogeneous_mixture"]["KaplanMeier"]["brier_mean"]
    passed = sum([h1, h2, h3])
    verdict = "成立 (Supported)" if passed == 3 else ("部分成立 (Partially Supported)" if passed >= 1 else "已否证 (Falsified)")

    payload = {
        "batch_id": "20261230-gem-29d6",
        "project_id": "survival-km-exp-weibull-cox-lab--gem29d6--p15",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_cindex_cox_weib_km": [
                summary["weibull_ph"]["Cox_PH"]["cindex_mean"],
                summary["weibull_ph"]["Weibull_AFT"]["cindex_mean"],
                summary["weibull_ph"]["KaplanMeier"]["cindex_mean"],
            ],
            "H1_pass": h1,
            "H2_weib_vs_exp_brier": [
                summary["weibull_ph"]["Weibull_AFT"]["brier_mean"],
                summary["weibull_ph"]["Exp_MLE"]["brier_mean"],
            ],
            "H2_pass": h2,
            "H3_weib_vs_km_mixture_brier": [
                summary["homogeneous_mixture"]["Weibull_AFT"]["brier_mean"],
                summary["homogeneous_mixture"]["KaplanMeier"]["brier_mean"],
            ],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=140)
    colors = ["#64748b", "#f59e0b", "#10b981", "#38bdf8"]
    # Panel 1: Weibull PH C-index
    c_means = [summary["weibull_ph"][m]["cindex_mean"] for m in methods]
    c_stds = [summary["weibull_ph"][m]["cindex_std"] for m in methods]
    b1 = axes[0].bar(methods, c_means, yerr=c_stds, capsize=4, color=colors, edgecolor="#0f172a")
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("Concordance Index (higher is better)")
    axes[0].set_title("Weibull PH Regime (C-Index)", fontweight="bold")
    axes[0].grid(axis="y", alpha=0.25)
    for b, val in zip(b1, c_means):
        axes[0].text(b.get_x() + b.get_width()/2, val + 0.03, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    # Panel 2: Homogeneous Mixture Brier Score
    br_means = [summary["homogeneous_mixture"][m]["brier_mean"] for m in methods]
    br_stds = [summary["homogeneous_mixture"][m]["brier_std"] for m in methods]
    b2 = axes[1].bar(methods, br_means, yerr=br_stds, capsize=4, color=colors, edgecolor="#0f172a")
    axes[1].set_ylim(0, max(br_means) * 1.28)
    axes[1].set_ylabel("Integrated Brier Score (lower is better)")
    axes[1].set_title("Homogeneous Bimodal Mixture (Brier Score)", fontweight="bold")
    axes[1].grid(axis="y", alpha=0.25)
    for b, val in zip(b2, br_means):
        axes[1].text(b.get_x() + b.get_width()/2, val + max(br_means)*0.04, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Right-Censored Survival Analysis Benchmark (12 Seeds)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P15] Verdict={verdict} | H1={h1} H2={h2} H3={h3}")


def self_test():
    (Xtr, ttr, etr), (Xte, _, _, Tte) = gen_survival("weibull_ph", 2901)
    km = fit_km(ttr, etr)
    s, _ = predict_km(*km, Xte, 1.0)
    assert np.all((s >= 0.0) & (s <= 1.0))
    cox = fit_cox_ph(Xtr, ttr, etr)
    sc, r = predict_cox(cox, Xte, 1.0)
    assert np.all((sc >= 0.0) & (sc <= 1.0)) and c_index(Tte, r) > 0.65
    print("[PASS] P15 survival analysis self-test passed.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)
