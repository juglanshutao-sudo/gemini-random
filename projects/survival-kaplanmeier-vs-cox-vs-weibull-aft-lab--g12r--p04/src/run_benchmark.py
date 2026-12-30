"""Run Right-Censored Survival Analysis Benchmark (KM vs Cox PH vs Weibull AFT) and plot 3-panel figure."""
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
    make_survival_dataset,
)

OUT_DIR = Path(__file__).resolve().parent.parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    seeds = list(range(10))

    # Panel 1: C-index under Weibull PH vs Non-PH Crossing Hazards (30% censoring)
    regime_stats = {}
    for regime in ("weibull_ph", "non_ph_crossing"):
        c_cox, c_weib, c_km = [], [], []
        for s in seeds:
            X, t, e, _ = make_survival_dataset(regime, n=420, censor_rate=0.30, seed=s)
            X_tr, t_tr, e_tr = X[:280], t[:280], e[:280]
            X_te, t_te, e_te = X[280:], t[280:], e[280:]
            m_cox = fit_cox_ph(X_tr, t_tr, e_tr)
            m_weib = fit_weibull_aft(X_tr, t_tr, e_tr)
            c_cox.append(harrell_c_index(t_te, e_te, X_te @ m_cox["beta"]))
            c_weib.append(harrell_c_index(t_te, e_te, -(X_te @ m_weib["beta"])))
            c_km.append(0.5)  # KM has no covariate stratification -> chance C-index
        regime_stats[regime] = {
            "CoxPH": {"mean": float(np.mean(c_cox)), "sd": float(np.std(c_cox))},
            "WeibullAFT": {"mean": float(np.mean(c_weib)), "sd": float(np.std(c_weib))},
            "KaplanMeier": {"mean": 0.5, "sd": 0.0},
        }

    # Panel 2: Censoring stress sweep (0%, 25%, 50%, 70%) on weibull_ph -> C-index & Survival Curve MAE
    censor_rates = [0.0, 0.25, 0.50, 0.70]
    censor_sweep = []
    for cr in censor_rates:
        cox_c, weib_c, km_mae, cox_mae, weib_mae = [], [], [], [], []
        for s in seeds:
            X, t, e, t_true = make_survival_dataset("weibull_ph", n=420, censor_rate=cr, seed=s)
            X_tr, t_tr, e_tr = X[:280], t[:280], e[:280]
            X_te, t_te, e_te, tt_te = X[280:], t[280:], e[280:], t_true[280:]
            grid = np.linspace(0.5, float(np.quantile(tt_te, 0.85)), 30)
            emp_s = np.array([np.mean(tt_te > g) for g in grid])

            km_t, km_s = kaplan_meier(t_tr, e_tr)
            s_km = eval_step_curve(grid, km_t, km_s)
            m_cox = fit_cox_ph(X_tr, t_tr, e_tr)
            s_cox = np.mean(predict_cox_survival(m_cox, X_te, grid), axis=0)
            m_weib = fit_weibull_aft(X_tr, t_tr, e_tr)
            s_weib = np.mean(predict_weibull_survival(m_weib, X_te, grid), axis=0)

            cox_c.append(harrell_c_index(t_te, e_te, X_te @ m_cox["beta"]))
            weib_c.append(harrell_c_index(t_te, e_te, -(X_te @ m_weib["beta"])))
            km_mae.append(float(np.mean(np.abs(s_km - emp_s))))
            cox_mae.append(float(np.mean(np.abs(s_cox - emp_s))))
            weib_mae.append(float(np.mean(np.abs(s_weib - emp_s))))
        censor_sweep.append({
            "censor_rate": cr,
            "CoxPH_c": float(np.mean(cox_c)),
            "WeibullAFT_c": float(np.mean(weib_c)),
            "KM_mae": float(np.mean(km_mae)),
            "CoxPH_mae": float(np.mean(cox_mae)),
            "WeibullAFT_mae": float(np.mean(weib_mae)),
        })

    # Panel 3: Representative Survival Curves (True Empirical vs KM vs Cox PH vs Weibull AFT at 35% censoring)
    X, t, e, tt = make_survival_dataset("weibull_ph", n=500, censor_rate=0.35, seed=0)
    grid = np.linspace(0.2, float(np.quantile(tt, 0.90)), 60)
    true_curve = np.array([np.mean(tt > g) for g in grid])
    km_t, km_s = kaplan_meier(t, e)
    km_curve = eval_step_curve(grid, km_t, km_s)
    cox_curve = np.mean(predict_cox_survival(fit_cox_ph(X, t, e), X, grid), axis=0)
    weib_curve = np.mean(predict_weibull_survival(fit_weibull_aft(X, t, e), X, grid), axis=0)

    metrics = {"regime_stats": regime_stats, "censor_sweep": censor_sweep}
    (OUT_DIR / "survival_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Plot 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)

    # Panel 1: C-index by Regime
    ax = axes[0]
    regs = ["weibull_ph", "non_ph_crossing"]
    x = np.arange(len(regs))
    w = 0.25
    ax.axhline(0.5, color="#6b7280", ls="--", lw=1.2)
    for idx, (m, col) in enumerate([("KaplanMeier", "#9ca3af"), ("CoxPH", "#1f77b4"), ("WeibullAFT", "#2ca02c")]):
        ys = [regime_stats[r][m]["mean"] for r in regs]
        esd = [regime_stats[r][m]["sd"] for r in regs]
        ax.bar(x + (idx - 1) * w, ys, width=w, yerr=esd, capsize=3, color=col, label=m)
    ax.set_xticks(x)
    ax.set_xticklabels(["Weibull PH\n(Proportional)", "Crossing Hazards\n(Non-PH Violation)"])
    ax.set_ylabel("Harrell's C-Index (mean +/- 1 SD)")
    ax.set_ylim(0.4, 0.92)
    ax.set_title("Discrimination: PH vs Non-PH (30% Censored)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel 2: Survival Curve MAE vs Censoring Rate
    ax = axes[1]
    crs = [r["censor_rate"] * 100 for r in censor_sweep]
    ax.plot(crs, [r["KM_mae"] for r in censor_sweep], "o-", color="#9ca3af", lw=2, label="KaplanMeier")
    ax.plot(crs, [r["CoxPH_mae"] for r in censor_sweep], "s-", color="#1f77b4", lw=2, label="CoxPH")
    ax.plot(crs, [r["WeibullAFT_mae"] for r in censor_sweep], "^-", color="#2ca02c", lw=2, label="WeibullAFT")
    ax.set_xticks(crs)
    ax.set_xlabel("Target Right-Censoring Rate (%)")
    ax.set_ylabel("Marginal Survival Curve MAE")
    ax.set_title("Calibration Drift Under Heavy Censoring")
    ax.grid(True, alpha=0.3)

    # Panel 3: Marginal Survival Curves S(t)
    ax = axes[2]
    ax.plot(grid, true_curve, color="#111827", lw=2.2, ls=":", label="True Uncensored S(t)")
    ax.step(grid, km_curve, where="post", color="#9ca3af", lw=2, label="KaplanMeier")
    ax.plot(grid, cox_curve, color="#1f77b4", lw=2, ls="-", label="CoxPH")
    ax.plot(grid, weib_curve, color="#2ca02c", lw=2, ls="--", label="WeibullAFT")
    ax.set_xlabel("Time t")
    ax.set_ylabel("Survival Probability S(t)")
    ax.set_title("Population Survival Curve Recovery (35% Censored)")
    ax.legend(fontsize=8.2, loc="upper right")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.94), fontsize=9.5)
    fig.suptitle("Right-Censored Survival Analysis Lab: Kaplan-Meier vs Cox PH vs Weibull AFT (10 Seeds)", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT_DIR / "survival_benchmark.png")
    plt.close(fig)
    print(
        f"P04 complete: PH Cox={regime_stats['weibull_ph']['CoxPH']['mean']:.3f} "
        f"Weibull={regime_stats['weibull_ph']['WeibullAFT']['mean']:.3f} | "
        f"NonPH Cox={regime_stats['non_ph_crossing']['CoxPH']['mean']:.3f}"
    )


if __name__ == "__main__":
    main()
