#!/usr/bin/env python3
"""
P15 Exploratory R&D Lab: Nonlinear State Estimation Tracking
Compares Linear-KF, Extended-KF (EKF), Unscented-KF (UKF), and Bootstrap-Particle-Filter (PF, N=300)
on Mildly-Nonlinear vs Strongly-Nonlinear Bimodal Benchmark (Gordon et al. 1993) across 12 seeds (3301..3312).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3301, 3313))
T_CRIT_11 = 2.201
T_STEPS = 80
N_TRAJ = 10


def f_step(x: float, t: int, regime: str) -> float:
    if regime == "mild_nonlinear":
        return 0.9 * x + 1.5 * math.sin(0.25 * x) + 2.0 * math.cos(0.3 * t)
    elif regime == "strong_bimodal":
        # Classic Gordon-Salmond-Smith (1993) UNGM benchmark
        return 0.5 * x + 25.0 * x / (1.0 + x * x) + 8.0 * math.cos(1.2 * t)
    raise ValueError(regime)


def df_dx(x: float, regime: str) -> float:
    if regime == "mild_nonlinear":
        return 0.9 + 1.5 * 0.25 * math.cos(0.25 * x)
    return 0.5 + 25.0 * (1.0 - x * x) / ((1.0 + x * x) ** 2)


def h_obs(x: float, regime: str) -> float:
    if regime == "mild_nonlinear":
        return x + 0.08 * x * x
    return (x * x) / 20.0


def dh_dx(x: float, regime: str) -> float:
    if regime == "mild_nonlinear":
        return 1.0 + 0.16 * x
    return x / 10.0


def generate_trajectory(rng: np.random.Generator, regime: str):
    q_var = 1.0 if regime == "mild_nonlinear" else 10.0
    r_var = 0.8 if regime == "mild_nonlinear" else 1.0
    xs = np.zeros(T_STEPS)
    ys = np.zeros(T_STEPS)
    x = rng.normal(0.0, math.sqrt(5.0))
    for t in range(T_STEPS):
        x = f_step(x, t, regime) + rng.normal(0.0, math.sqrt(q_var))
        y = h_obs(x, regime) + rng.normal(0.0, math.sqrt(r_var))
        xs[t] = x
        ys[t] = y
    return xs, ys, q_var, r_var


def run_ekf(ys: np.ndarray, q_var: float, r_var: float, regime: str, linear_only: bool = False) -> np.ndarray:
    m, P = 0.0, 5.0
    est = np.zeros(len(ys))
    for t, y in enumerate(ys):
        if linear_only:
            F = 0.9 if regime == "mild_nonlinear" else 0.5
            m_pred = F * m + (2.0 * math.cos(0.3 * t) if regime == "mild_nonlinear" else 8.0 * math.cos(1.2 * t))
            P_pred = F * P * F + q_var
            H = 1.0 if regime == "mild_nonlinear" else 0.1
            y_pred = H * m_pred
        else:
            F = df_dx(m, regime)
            m_pred = f_step(m, t, regime)
            P_pred = F * P * F + q_var
            H = dh_dx(m_pred, regime)
            y_pred = h_obs(m_pred, regime)
        S = H * P_pred * H + r_var
        K = (P_pred * H) / max(S, 1e-9)
        m = m_pred + K * (y - y_pred)
        P = max(1e-6, (1.0 - K * H) * P_pred)
        est[t] = m
    return est


def run_ukf(ys: np.ndarray, q_var: float, r_var: float, regime: str) -> np.ndarray:
    m, P = 0.0, 5.0
    est = np.zeros(len(ys))
    kappa = 2.0
    w0 = kappa / (1.0 + kappa)
    wi = 0.5 / (1.0 + kappa)
    weights = np.array([w0, wi, wi])
    for t, y in enumerate(ys):
        sd = math.sqrt((1.0 + kappa) * max(P, 1e-6))
        sig = np.array([m, m + sd, m - sd])
        f_sig = np.array([f_step(float(s), t, regime) for s in sig])
        m_pred = float(np.sum(weights * f_sig))
        P_pred = float(np.sum(weights * (f_sig - m_pred) ** 2)) + q_var

        sd2 = math.sqrt((1.0 + kappa) * max(P_pred, 1e-6))
        sig2 = np.array([m_pred, m_pred + sd2, m_pred - sd2])
        h_sig = np.array([h_obs(float(s), regime) for s in sig2])
        y_pred = float(np.sum(weights * h_sig))
        S = float(np.sum(weights * (h_sig - y_pred) ** 2)) + r_var
        C_xy = float(np.sum(weights * (sig2 - m_pred) * (h_sig - y_pred)))
        K = C_xy / max(S, 1e-9)
        m = m_pred + K * (y - y_pred)
        P = max(1e-6, P_pred - K * S * K)
        est[t] = m
    return est


def run_pf(ys: np.ndarray, q_var: float, r_var: float, regime: str, rng: np.random.Generator, n_part: int = 300) -> np.ndarray:
    parts = rng.normal(0.0, math.sqrt(5.0), size=n_part)
    est = np.zeros(len(ys))
    q_sd = math.sqrt(q_var)
    for t, y in enumerate(ys):
        if regime == "mild_nonlinear":
            parts = 0.9 * parts + 1.5 * np.sin(0.25 * parts) + 2.0 * math.cos(0.3 * t) + rng.normal(0.0, q_sd, size=n_part)
            h_p = parts + 0.08 * parts * parts
        else:
            parts = 0.5 * parts + 25.0 * parts / (1.0 + parts * parts) + 8.0 * math.cos(1.2 * t) + rng.normal(0.0, q_sd, size=n_part)
            h_p = (parts * parts) / 20.0
        log_w = -0.5 * ((y - h_p) ** 2) / r_var
        log_w -= np.max(log_w)
        w = np.exp(log_w)
        w_sum = float(np.sum(w))
        w = w / w_sum if w_sum > 1e-12 else np.full(n_part, 1.0 / n_part)
        est[t] = float(np.sum(w * parts))
        # Systematic resampling
        positions = (rng.random() + np.arange(n_part)) / n_part
        csum = np.cumsum(w)
        csum[-1] = 1.0
        idx = np.searchsorted(csum, positions)
        parts = parts[idx]
    return est


def paired_t_test(a: list, b: list) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff))
    t_stat = mean_d / se if se > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 4),
        "sd_diff": round(sd_d, 4),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(diff < 0.0)),
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    regimes = ["mild_nonlinear", "strong_bimodal"]
    methods = ["Linear-KF", "EKF", "UKF", "Particle-Filter-300"]
    raw = {r: {m: [] for m in methods} for r in regimes}

    for r_idx, regime in enumerate(regimes):
        for seed in SEEDS:
            rng = np.random.default_rng(seed * 100 + r_idx)
            per_m = {m: [] for m in methods}
            for _ in range(N_TRAJ):
                xs, ys, qv, rv = generate_trajectory(rng, regime)
                preds = {
                    "Linear-KF": run_ekf(ys, qv, rv, regime, linear_only=True),
                    "EKF": run_ekf(ys, qv, rv, regime, linear_only=False),
                    "UKF": run_ukf(ys, qv, rv, regime),
                    "Particle-Filter-300": run_pf(ys, qv, rv, regime, rng, n_part=300),
                }
                for m, est in preds.items():
                    per_m[m].append(float(np.sqrt(np.mean((est - xs) ** 2))))
            for m in methods:
                raw[regime][m].append(float(np.mean(per_m[m])))

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            vals = raw[r][m]
            summary[r][m] = {
                "rmse_mean": round(float(np.mean(vals)), 3),
                "rmse_sd": round(float(np.std(vals, ddof=1)), 3),
            }

    tests = {
        "strong_pf_vs_ekf": paired_t_test(raw["strong_bimodal"]["Particle-Filter-300"], raw["strong_bimodal"]["EKF"]),
        "strong_pf_vs_ukf": paired_t_test(raw["strong_bimodal"]["Particle-Filter-300"], raw["strong_bimodal"]["UKF"]),
        "strong_ukf_vs_ekf": paired_t_test(raw["strong_bimodal"]["UKF"], raw["strong_bimodal"]["EKF"]),
        "mild_ukf_vs_lkf": paired_t_test(raw["mild_nonlinear"]["UKF"], raw["mild_nonlinear"]["Linear-KF"]),
        "mild_pf_vs_ukf": paired_t_test(raw["mild_nonlinear"]["Particle-Filter-300"], raw["mild_nonlinear"]["UKF"]),
    }

    c1 = tests["strong_pf_vs_ekf"]["significant"] and tests["strong_pf_vs_ekf"]["mean_diff"] < 0
    c2 = tests["strong_pf_vs_ukf"]["significant"] and tests["strong_pf_vs_ukf"]["mean_diff"] < 0
    c3 = tests["mild_ukf_vs_lkf"]["significant"] and tests["mild_ukf_vs_lkf"]["mean_diff"] < 0

    if c1 and c2 and c3:
        verdict, verdict_en = "成立", "Supported"
    elif (c1 or c2) and c3:
        verdict, verdict_en = "部分成立", "Partially Supported"
    elif c1 and c2:
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "ekf-ukf-particle-nonlinear-lab--gem33b2--p15",
        "seeds": SEEDS,
        "t_steps": T_STEPS,
        "trajectories_per_seed": N_TRAJ,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_strong_pf_beats_ekf": c1,
            "c2_strong_pf_beats_ukf": c2,
            "c3_mild_ukf_beats_linear_kf": c3,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    methods = ["Linear-KF", "EKF", "UKF", "Particle-Filter-300"]
    short = ["Linear\nKF", "EKF", "UKF", "Particle\nFilter"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=150)
    panels = [
        ("mild_nonlinear", "Mildly Nonlinear Tracking (T=80)"),
        ("strong_bimodal", "Strongly Nonlinear UNGM Bimodal (Gordon 1993)"),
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
        ax.set_ylabel("State Estimation RMSE (lower=better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val, sd = means[idx], sds[idx]
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.03, f"{val:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P15 Nonlinear State Estimation (12 Seeds x 10 Traj) | Verdict: {res['verdict_en']}", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    # Finite-difference Jacobian checks for EKF
    for reg in ("mild_nonlinear", "strong_bimodal"):
        x0 = 1.3
        eps = 1e-6
        num_df = (f_step(x0 + eps, 2, reg) - f_step(x0 - eps, 2, reg)) / (2 * eps)
        num_dh = (h_obs(x0 + eps, reg) - h_obs(x0 - eps, reg)) / (2 * eps)
        assert abs(num_df - df_dx(x0, reg)) < 1e-5
        assert abs(num_dh - dh_dx(x0, reg)) < 1e-5
    print("P15 self-test: 2/2 analytical vs finite-diff Jacobian checks PASSED")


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
