"""Run P02 Preference Alignment benchmark (DPO vs IPO vs KTO vs SimPO) across 10 seeds."""
from __future__ import annotations
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from preference_opt import generate_dataset, train_preference_model, evaluate_policy

RESULTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_regime(name: str, noise_rate: float, length_confound: float, seeds: int = 10):
    methods = ["DPO", "IPO", "KTO", "SimPO"]
    out = {m: [] for m in methods}
    for s in range(seeds):
        train_ds, _ = generate_dataset(400, 8, 12, noise_rate=noise_rate, length_confound=length_confound, seed=100 + s)
        test_ds, _ = generate_dataset(400, 8, 12, noise_rate=0.0, length_confound=0.0, seed=500 + s)
        # Keep true_rewards aligned with same w_true by reusing train generator's w_true? Wait:
        # generate_dataset creates a different w_true per seed! Let's fix that by splitting one 800-prompt dataset!
        full_ds, _ = generate_dataset(800, 8, 12, noise_rate=noise_rate, length_confound=length_confound, seed=100 + s)
        from preference_opt import PrefDataset
        train_ds = PrefDataset(full_ds.phi[:400], full_ds.lengths[:400], full_ds.true_rewards[:400], full_ds.w_idx[:400], full_ds.l_idx[:400])
        test_ds = PrefDataset(full_ds.phi[400:], full_ds.lengths[400:], full_ds.true_rewards[400:], full_ds.w_idx[400:], full_ds.l_idx[400:])
        theta_ref = np.zeros(12, dtype=float)
        for m in methods:
            theta = train_preference_model(m, train_ds, theta_ref, beta=0.5, lr=0.25, steps=180)
            out[m].append(evaluate_policy(theta, theta_ref, test_ds))
    summary = {}
    for m in methods:
        vals = out[m]
        summary[m] = {
            "win_rate_mean": float(np.mean([v["win_rate"] for v in vals])),
            "win_rate_sd": float(np.std([v["win_rate"] for v in vals], ddof=1)),
            "kl_mean": float(np.mean([v["kl"] for v in vals])),
            "kl_sd": float(np.std([v["kl"] for v in vals], ddof=1)),
            "mean_len": float(np.mean([v["mean_len"] for v in vals])),
            "reward_gain_mean": float(np.mean([v["reward_gain"] for v in vals])),
        }
    return summary


def main():
    regimes = {
        "clean_0pct": run_regime("clean_0pct", noise_rate=0.0, length_confound=0.0, seeds=10),
        "noisy_25pct": run_regime("noisy_25pct", noise_rate=0.25, length_confound=0.0, seeds=10),
        "length_confounded": run_regime("length_confounded", noise_rate=0.05, length_confound=1.2, seeds=10),
    }
    noise_sweep = {}
    for nr in [0.0, 0.1, 0.2, 0.3]:
        noise_sweep[str(nr)] = run_regime(f"noise_{nr}", noise_rate=nr, length_confound=0.0, seeds=10)

    payload = {"regimes": regimes, "noise_sweep": noise_sweep}
    (RESULTS_DIR / "alignment_metrics.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    methods = ["DPO", "IPO", "KTO", "SimPO"]
    colors = {"DPO": "#e63946", "IPO": "#1d3557", "KTO": "#2a9d8f", "SimPO": "#f4a261"}

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("Preference Alignment Lab: DPO vs IPO vs KTO vs SimPO (10 Seeds, Held-Out Test)", fontsize=13, fontweight="bold", y=0.98)

    # Panel 1: Win Rate by Regime
    ax = axes[0]
    rnames = ["clean_0pct", "noisy_25pct", "length_confounded"]
    rlabels = ["Clean (0%)", "Noisy (25%)", "Length-Confounded"]
    x = np.arange(len(rnames))
    w = 0.19
    for i, m in enumerate(methods):
        means = [regimes[r][m]["win_rate_mean"] * 100 for r in rnames]
        sds = [regimes[r][m]["win_rate_sd"] * 100 for r in rnames]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=sds, capsize=3, color=colors[m], label=m, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=9.5)
    ax.set_ylabel("Held-Out Win Rate vs Ref (%)")
    ax.set_ylim(50, 105)
    ax.set_title("True-Quality Win Rate Across Regimes", fontsize=11, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.5, loc="lower left")

    # Panel 2: KL Drift vs Label Noise
    ax = axes[1]
    nrs = [0.0, 0.1, 0.2, 0.3]
    for m in methods:
        kls = [noise_sweep[str(nr)][m]["kl_mean"] for nr in nrs]
        sds = [noise_sweep[str(nr)][m]["kl_sd"] for nr in nrs]
        ax.errorbar([nr * 100 for nr in nrs], kls, yerr=sds, marker="o", lw=2.0, capsize=3, color=colors[m], label=m)
    ax.set_title("KL Divergence Drift vs Label Noise", fontsize=11, fontweight="bold")
    ax.set_xlabel("Preference Label Flip Noise (%)")
    ax.set_ylabel("Exact KL(pi || pi_ref) (nats)")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.5)

    # Panel 3: Length-Confounded Mean Response Length vs Reward Gain
    ax = axes[2]
    for m in methods:
        d = regimes["length_confounded"][m]
        ax.scatter(d["mean_len"], d["reward_gain_mean"], s=110, color=colors[m], label=m, zorder=4)
        ax.annotate(m, (d["mean_len"], d["reward_gain_mean"]), textcoords="offset points", xytext=(6, 5), fontsize=9.5, fontweight="bold", color=colors[m])
    ax.axvline(35.0, color="#666", ls="--", lw=1.2, label="Unbiased Len (35)")
    ax.set_title("Length-Confounded Regime:\nTrue Reward Gain vs Output Length", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Expected Policy Response Length (tokens)")
    ax.set_ylabel("Held-Out True Reward Gain")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2, loc="lower right")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "alignment_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P02 alignment benchmark")
    for rname, d in regimes.items():
        print(f"--- {rname} ---")
        for m in methods:
            print(f"  {m:6s} win={d[m]['win_rate_mean']*100:5.1f}% kl={d[m]['kl_mean']:.3f} len={d[m]['mean_len']:.1f} gain={d[m]['reward_gain_mean']:.3f}")


if __name__ == "__main__":
    main()
