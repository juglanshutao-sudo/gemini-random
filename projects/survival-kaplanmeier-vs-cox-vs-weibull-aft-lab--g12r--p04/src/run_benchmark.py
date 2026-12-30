"""V2 Benchmark for P04: Kaplan-Meier vs Cox PH (Exact Breslow) vs Weibull AFT + Uno IPCW."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from survival_models import (
    kaplan_meier,
    eval_step_curve,
    fit_cox_ph,
    predict_cox_survival,
    fit_weibull_aft,
    predict_weibull_survival,
    harrell_c_index,
    uno_ipcw_c_index,
    generate_survival_data,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    seeds = list(range(10))
    n_total = 480
    n_tr = 320

    # Panel 1: Discrimination across 3 Regimes (Weibull PH, Bimodal PH, Non-PH Crossing) at 30% censoring
    regimes = ["weibull_ph", "bimodal_ph", "non_ph_crossing"]
    regime_stats = {}
    for reg in regimes:
        c_cox, c_aft, c_uno_cox, c_uno_aft, c_oracle = [], [], [], [], []
        mae_cox, mae_aft = [], []
        for s in seeds:
            X, t, e, true_t, oracle_r = generate_survival_data(n_total, reg, 0.30, s)
            X_tr, t_tr, e_tr = X[:n_tr], t[:n_tr], e[:n_tr]
            X_te, t_te, e_te, true_te, or_te = X[n_tr:], t[n_tr:], e[n_tr:], true_t[n_tr:], oracle_r[n_tr:]

            cox = fit_cox_ph(X_tr, t_tr, e_tr)
            aft = fit_weibull_aft(X_tr, t_tr, e_tr)
            r_cox = X_te @ cox["beta"]
            r_aft = -(X_te @ aft["beta"])

            c_cox.append(harrell_c_index(t_te, e_te, r_cox))
            c_aft.append(harrell_c_index(t_te, e_te, r_aft))
            c_uno_cox.append(uno_ipcw_c_index(t_tr, e_tr, t_te, e_te, r_cox))
            c_uno_aft.append(uno_ipcw_c_index(t_tr, e_tr, t_te, e_te, r_aft))
            c_oracle.append(harrell_c_index(t_te, e_te, or_te))

            # Calibration MAE on held-out test set
            grid = np.linspace(0.5, float(np.percentile(true_te, 85)), 30)
            emp_s = np.array([np.mean(true_te > g) for g in grid])
            s_cox = np.mean(predict_cox_survival(cox, X_te, grid), axis=0)
            s_aft = np.mean(predict_weibull_survival(aft, X_te, grid), axis=0)
            mae_cox.append(float(np.mean(np.abs(s_cox - emp_s))))
            mae_aft.append(float(np.mean(np.abs(s_aft - emp_s))))

        regime_stats[reg] = {
            "CoxPH_harrell": {"mean": float(np.mean(c_cox)), "sd": float(np.std(c_cox))},
            "WeibullAFT_harrell": {"mean": float(np.mean(c_aft)), "sd": float(np.std(c_aft))},
            "CoxPH_uno_ipcw": {"mean": float(np.mean(c_uno_cox)), "sd": float(np.std(c_uno_cox))},
            "WeibullAFT_uno_ipcw": {"mean": float(np.mean(c_uno_aft)), "sd": float(np.std(c_uno_aft))},
            "Oracle_harrell": {"mean": float(np.mean(c_oracle)), "sd": float(np.std(c_oracle))},
            "CoxPH_curve_mae": {"mean": float(np.mean(mae_cox)), "sd": float(np.std(mae_cox))},
            "WeibullAFT_curve_mae": {"mean": float(np.mean(mae_aft)), "sd": float(np.std(mae_aft))},
        }

    # Panel 2: Calibration MAE under Heavy Censoring (Bimodal PH, 10 seeds with SD error bars!)
    censor_levels = [0.0, 0.25, 0.50, 0.70]
    censor_sweep = []
    for cr in censor_levels:
        km_maes, cox_maes, aft_maes, realized = [], [], [], []
        for s in seeds:
            X, t, e, true_t, _ = generate_survival_data(n_total, "bimodal_ph", cr, s)
            X_tr, t_tr, e_tr = X[:n_tr], t[:n_tr], e[:n_tr]
            X_te, true_te = X[n_tr:], true_t[n_tr:]
            realized.append(float(1.0 - np.mean(e_tr)))

            grid = np.linspace(0.5, 16.0, 32)
            emp_s = np.array([np.mean(true_te > g) for g in grid])

            km_t, km_s = kaplan_meier(t_tr, e_tr)
            s_km = eval_step_curve(km_t, km_s, grid)
            cox = fit_cox_ph(X_tr, t_tr, e_tr)
            s_cox = np.mean(predict_cox_survival(cox, X_te, grid), axis=0)
            aft = fit_weibull_aft(X_tr, t_tr, e_tr)
            s_aft = np.mean(predict_weibull_survival(aft, X_te, grid), axis=0)

            km_maes.append(float(np.mean(np.abs(s_km - emp_s))))
            cox_maes.append(float(np.mean(np.abs(s_cox - emp_s))))
            aft_maes.append(float(np.mean(np.abs(s_aft - emp_s))))

        censor_sweep.append({
            "target_censor_rate": cr,
            "realized_censor_mean": float(np.mean(realized)),
            "KM_mae": {"mean": float(np.mean(km_maes)), "sd": float(np.std(km_maes))},
            "CoxPH_mae": {"mean": float(np.mean(cox_maes)), "sd": float(np.std(cox_maes))},
            "WeibullAFT_mae": {"mean": float(np.mean(aft_maes)), "sd": float(np.std(aft_maes))},
        })

    # Panel 3: Held-Out Test Population Curve Recovery on Bimodal PH (30% Censored, 10 Seeds Mean ± SD, saved in JSON!)
    grid_p3 = np.linspace(0.0, 16.0, 41)
    true_curves, km_curves, cox_curves, aft_curves = [], [], [], []
    for s in seeds:
        X, t, e, true_t, _ = generate_survival_data(n_total, "bimodal_ph", 0.30, s)
        X_tr, t_tr, e_tr = X[:n_tr], t[:n_tr], e[:n_tr]
        X_te, true_te = X[n_tr:], true_t[n_tr:]
        true_curves.append([float(np.mean(true_te > g)) for g in grid_p3])
        km_t, km_s = kaplan_meier(t_tr, e_tr)
        km_curves.append(eval_step_curve(km_t, km_s, grid_p3).tolist())
        cox = fit_cox_ph(X_tr, t_tr, e_tr)
        cox_curves.append(np.mean(predict_cox_survival(cox, X_te, grid_p3), axis=0).tolist())
        aft = fit_weibull_aft(X_tr, t_tr, e_tr)
        aft_curves.append(np.mean(predict_weibull_survival(aft, X_te, grid_p3), axis=0).tolist())

    curve_panel3 = {
        "regime": "bimodal_ph",
        "censor_rate": 0.30,
        "grid_t": grid_p3.tolist(),
        "True_mean": np.mean(true_curves, axis=0).tolist(),
        "KM_mean": np.mean(km_curves, axis=0).tolist(),
        "KM_sd": np.std(km_curves, axis=0).tolist(),
        "CoxPH_mean": np.mean(cox_curves, axis=0).tolist(),
        "CoxPH_sd": np.std(cox_curves, axis=0).tolist(),
        "WeibullAFT_mean": np.mean(aft_curves, axis=0).tolist(),
        "WeibullAFT_sd": np.std(aft_curves, axis=0).tolist(),
    }

    payload = {
        "metadata": {
            "n_seeds": len(seeds),
            "seeds": seeds,
            "n_total": n_total,
            "n_train": n_tr,
            "n_test": n_total - n_tr,
            "censoring_mechanism": "uniform administrative right-censoring",
        },
        "regime_comparison": regime_stats,
        "censor_sweep_bimodal_ph": censor_sweep,
        "heldout_curve_recovery_bimodal_ph": curve_panel3,
    }
    (RESULTS_DIR / "survival_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 1x3 figure with error bars on ALL 3 panels + oracle ceiling + clear Cox vs Weibull separation!
    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.9), dpi=160)

    # Panel 1: Uno IPCW C-Index across 3 Regimes
    ax = axes[0]
    x = np.arange(len(regimes))
    w = 0.28
    cox_u = [regime_stats[r]["CoxPH_uno_ipcw"]["mean"] for r in regimes]
    cox_s = [regime_stats[r]["CoxPH_uno_ipcw"]["sd"] for r in regimes]
    aft_u = [regime_stats[r]["WeibullAFT_uno_ipcw"]["mean"] for r in regimes]
    aft_s = [regime_stats[r]["WeibullAFT_uno_ipcw"]["sd"] for r in regimes]
    ora_u = [regime_stats[r]["Oracle_harrell"]["mean"] for r in regimes]

    ax.bar(x - w / 2, cox_u, w, yerr=cox_s, capsize=3, label="Cox PH (Breslow)", color="#1f77b4")
    ax.bar(x + w / 2, aft_u, w, yerr=aft_s, capsize=3, label="Weibull AFT", color="#2ca02c")
    ax.scatter(x, ora_u, color="#111111", marker="D", s=45, zorder=5, label="Oracle DGP Ceiling")
    ax.axhline(0.5, color="#888", ls="--", lw=1.2, label="Chance / KM (no cov.)")
    ax.set_xticks(x)
    ax.set_xticklabels(["Weibull PH", "Bimodal PH", "Non-PH Crossing"], fontsize=9)
    ax.set_ylim(0.45, 0.96)
    ax.set_ylabel("Uno IPCW C-Index (higher better)")
    ax.set_title("Discrimination Across 3 Regimes (30% Censored)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8, loc="upper right")

    # Panel 2: Held-Out Curve MAE under Heavy Censoring (Bimodal PH, WITH SD error bars!)
    ax = axes[1]
    xs = [r["target_censor_rate"] * 100 for r in censor_sweep]
    for label, key, col in [
        ("Kaplan-Meier", "KM_mae", "#8c564b"),
        ("Cox PH (semi-param)", "CoxPH_mae", "#1f77b4"),
        ("Weibull AFT (param)", "WeibullAFT_mae", "#2ca02c"),
    ]:
        ym = [r[key]["mean"] for r in censor_sweep]
        ys = [r[key]["sd"] for r in censor_sweep]
        ax.errorbar(xs, ym, yerr=ys, marker="o", lw=2.2, capsize=3, color=col, label=label)
    ax.set_xlabel("Target Censoring Rate (%) — Bimodal PH")
    ax.set_ylabel("Held-Out Survival Curve MAE (lower better)")
    ax.set_title("Calibration Error vs Censoring (10 Seeds, Mean ± SD)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper left")

    # Panel 3: Held-Out Bimodal PH Survival Curve Recovery (Mean ± SD bands, Cox vs Weibull distinction!)
    ax = axes[2]
    gt = np.array(curve_panel3["grid_t"])
    ax.plot(gt, curve_panel3["True_mean"], "k--", lw=2.2, label="True Uncensored S(t)")
    for label, mk, sk, col in [
        ("Kaplan-Meier", "KM_mean", "KM_sd", "#8c564b"),
        ("Cox PH (Breslow)", "CoxPH_mean", "CoxPH_sd", "#1f77b4"),
        ("Weibull AFT", "WeibullAFT_mean", "WeibullAFT_sd", "#2ca02c"),
    ]:
        m = np.array(curve_panel3[mk])
        sd = np.array(curve_panel3[sk])
        ax.plot(gt, m, lw=2.0, color=col, label=label)
        ax.fill_between(gt, np.clip(m - sd, 0, 1), np.clip(m + sd, 0, 1), color=col, alpha=0.14)
    ax.set_xlabel("Time t (Bimodal Hazard Jump on [6, 10])")
    ax.set_ylabel("Held-Out Survival Probability S(t)")
    ax.set_title("Held-Out Curve Recovery (30% Censored, Mean ± SD)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right")

    fig.suptitle("Right-Censored Survival Analysis: Kaplan-Meier vs Cox PH vs Weibull AFT (10 Seeds)", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(RESULTS_DIR / "survival_benchmark.png")
    plt.close(fig)
    print(
        f"P04 V2 done: BimodalPH Cox_MAE={regime_stats['bimodal_ph']['CoxPH_curve_mae']['mean']:.4f} "
        f"vs Weibull_MAE={regime_stats['bimodal_ph']['WeibullAFT_curve_mae']['mean']:.4f} | "
        f"NonPH Uno Cox={regime_stats['non_ph_crossing']['CoxPH_uno_ipcw']['mean']:.3f}"
    )


if __name__ == "__main__":
    main()
