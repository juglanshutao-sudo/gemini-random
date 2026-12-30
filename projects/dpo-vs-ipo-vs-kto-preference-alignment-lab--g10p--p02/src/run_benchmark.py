"""Run P02 Preference Alignment V2 benchmark with KL-Pareto beta sweep, isolated length confound, and clean error bars."""
from __future__ import annotations
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from preference_opt import PrefDataset, generate_dataset, train_preference_model, evaluate_policy

RESULTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_regime(noise_rate: float, length_confound: float, beta: float = 0.5, seeds: int = 10):
    methods = ["DPO", "IPO", "KTO", "SimPO"]
    out = {m: [] for m in methods}
    for s in range(seeds):
        full_ds, _ = generate_dataset(800, 8, 12, noise_rate=noise_rate, length_confound=length_confound, seed=100 + s)
        train_ds = PrefDataset(full_ds.phi[:400], full_ds.lengths[:400], full_ds.true_rewards[:400], full_ds.w_idx[:400], full_ds.l_idx[:400])
        test_ds = PrefDataset(full_ds.phi[400:], full_ds.lengths[400:], full_ds.true_rewards[400:], full_ds.w_idx[400:], full_ds.l_idx[400:])
        theta_ref = np.zeros(12, dtype=float)
        for m in methods:
            theta = train_preference_model(m, train_ds, theta_ref, beta=beta, lr=0.25, steps=180)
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
            "mean_len_sd": float(np.std([v["mean_len"] for v in vals], ddof=1)),
            "reward_gain_mean": float(np.mean([v["reward_gain"] for v in vals])),
            "reward_gain_sd": float(np.std([v["reward_gain"] for v in vals], ddof=1)),
        }
    return summary


def main():
    clean = run_regime(noise_rate=0.0, length_confound=0.0, beta=0.5, seeds=10)
    regimes = {
        "clean_0pct": clean,
        "noisy_25pct": run_regime(noise_rate=0.25, length_confound=0.0, beta=0.5, seeds=10),
        "length_pos": run_regime(noise_rate=0.0, length_confound=1.2, beta=0.5, seeds=10),
        "length_neg": run_regime(noise_rate=0.0, length_confound=-1.2, beta=0.5, seeds=10),
    }
    # Beta Pareto sweep on noisy_25pct to compare true reward gain at matched KL budgets
    betas = [0.1, 0.25, 0.5, 1.0, 2.0]
    pareto_noisy = {str(b): run_regime(noise_rate=0.25, length_confound=0.0, beta=b, seeds=10) for b in betas}

    payload = {"regimes": regimes, "pareto_noisy_betas": pareto_noisy}
    (RESULTS_DIR / "alignment_metrics.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    methods = ["DPO", "IPO", "KTO", "SimPO"]
    colors = {"DPO": "#e63946", "IPO": "#1d3557", "KTO": "#2a9d8f", "SimPO": "#f4a261"}
    markers = {"DPO": "o", "IPO": "s", "KTO": "^", "SimPO": "D"}

    fig, axes = plt.subplots(1, 3, figsize=(17.0, 5.4), dpi=160)
    fig.suptitle("Preference Alignment Lab (V2): DPO vs IPO vs KTO vs SimPO (10 Seeds, +/-1 SD)", fontsize=13, fontweight="bold", y=0.98)

    # Panel 1: Win Rate by Regime (legend outside top)
    ax = axes[0]
    rnames = ["clean_0pct", "noisy_25pct", "length_pos", "length_neg"]
    rlabels = ["Clean\n(0%)", "Noisy\n(25%)", "Len Bias\n(+1.2)", "Len Bias\n(-1.2)"]
    x = np.arange(len(rnames))
    w = 0.19
    for i, m in enumerate(methods):
        means = [regimes[r][m]["win_rate_mean"] * 100 for r in rnames]
        sds = [regimes[r][m]["win_rate_sd"] * 100 for r in rnames]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=sds, capsize=2.8, color=colors[m], label=m, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=9)
    ax.set_ylabel("Held-Out Win Rate vs Ref (% +/- 1 SD)")
    ax.set_ylim(50, 108)
    ax.set_title("True-Quality Win Rate Across Regimes", fontsize=11, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2, ncol=4, loc="upper center")

    # Panel 2: KL-Matched Pareto Frontier under 25% Noise
    ax = axes[1]
    for m in methods:
        kls = [pareto_noisy[str(b)][m]["kl_mean"] for b in betas]
        gains = [pareto_noisy[str(b)][m]["reward_gain_mean"] for b in betas]
        order = np.argsort(kls)
        ax.plot([kls[i] for i in order], [gains[i] for i in order], marker=markers[m], lw=2.0, color=colors[m], label=m)
    ax.set_title("25% Noise KL-Reward Pareto (beta in 0.1..2.0)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Exact KL(pi || pi_ref) (nats)")
    ax.set_ylabel("Held-Out True Reward Gain")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.5, loc="lower right")

    # Panel 3: Positive Length-Confounded Regime with +/- 1 SD xerr & yerr and padded bounds
    ax = axes[2]
    offsets = {"DPO": (8, 6), "IPO": (8, 6), "KTO": (-36, 6), "SimPO": (-42, -16)}
    for m in methods:
        d = regimes["length_pos"][m]
        ax.errorbar(
            d["mean_len"], d["reward_gain_mean"],
            xerr=d["mean_len_sd"], yerr=d["reward_gain_sd"],
            fmt=markers[m], markersize=7.5, capsize=3.5, color=colors[m], label=m, zorder=4
        )
        dx, dy = offsets[m]
        ax.annotate(m, (d["mean_len"], d["reward_gain_mean"]), textcoords="offset points", xytext=(dx, dy), fontsize=9.2, fontweight="bold", color=colors[m])
    ax.axvline(35.0, color="#666", ls="--", lw=1.2, label="Unbiased Len (35)")
    ax.set_xlim(33.5, 52.5)
    ax.set_ylim(0.15, 1.30)
    ax.set_title("Length-Confounded (+1.2, 0% Noise):\nTrue Reward Gain vs Output Length (+/-1 SD)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Expected Policy Response Length (tokens)")
    ax.set_ylabel("Held-Out True Reward Gain")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.0, loc="lower right")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "alignment_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P02 V2 alignment benchmark")
    for rname, d in regimes.items():
        print(f"--- {rname} ---")
        for m in methods:
            print(f"  {m:6s} win={d[m]['win_rate_mean']*100:5.1f}% kl={d[m]['kl_mean']:.3f} len={d[m]['mean_len']:.1f} gain={d[m]['reward_gain_mean']:.3f}")


if __name__ == "__main__":
    main()
