"""Run P02 V2 positional encoding benchmark (15 seeds, ddof=1, log2 axis, norm entropy)."""
from __future__ import annotations
import json, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pos_encodings import evaluate_extrapolation

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    methods = ["Sinusoidal", "RoPE", "YaRN-NTK", "ALiBi"]
    lengths = [64, 128, 256, 512]
    seeds = list(range(15))
    records = []
    for m in methods:
        for L in lengths:
            runs = [evaluate_extrapolation(m, seq_len=L, train_len=64, d_head=32, n_queries=32, seed=s) for s in seeds]
            records.append({
                "method": m,
                "seq_len": L,
                "acc_mean": float(np.mean([r["top1_acc"] for r in runs])),
                "acc_std": float(np.std([r["top1_acc"] for r in runs], ddof=1)),
                "tprob_mean": float(np.mean([r["target_prob"] for r in runs])),
                "tprob_std": float(np.std([r["target_prob"] for r in runs], ddof=1)),
                "nll_mean": float(np.mean([r["target_nll"] for r in runs])),
                "nll_std": float(np.std([r["target_nll"] for r in runs], ddof=1)),
                "norm_entropy_mean": float(np.mean([r["norm_entropy"] for r in runs])),
                "norm_entropy_std": float(np.std([r["norm_entropy"] for r in runs], ddof=1)),
            })

    (RESULTS_DIR / "pos_extrap_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    colors = {"Sinusoidal": "#e63946", "RoPE": "#f4a261", "YaRN-NTK": "#2a9d8f", "ALiBi": "#1d3557"}
    markers = {"Sinusoidal": "x", "RoPE": "^", "YaRN-NTK": "o", "ALiBi": "s"}

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.3), dpi=160)
    fig.suptitle("Positional Encoding Extrapolation (Unmodified Formulations, L_train=64 -> 512, 15 Seeds)", fontsize=13.0, fontweight="bold", y=0.99)

    ax = axes[0]
    for m in methods:
        sub = [r for r in records if r["method"] == m]
        xs = [r["seq_len"] for r in sub]
        ys = np.array([100 * r["acc_mean"] for r in sub])
        sd = np.array([100 * r["acc_std"] for r in sub])
        ax.plot(xs, ys, color=colors[m], marker=markers[m], lw=2.1, label=m)
        ax.fill_between(xs, np.clip(ys - sd, 0, 100), np.clip(ys + sd, 0, 100), color=colors[m], alpha=0.14)
    ax.plot(lengths, [100.0 / L for L in lengths], "k:", lw=1.2, label="Chance (1/L)")
    ax.set_xscale("log", base=2); ax.set_xticks(lengths); ax.set_xticklabels([str(x) for x in lengths])
    ax.set_title("Associative Recall Top-1 Accuracy (%)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Context Length L (log2)"); ax.set_ylabel("Top-1 Accuracy (%)")
    ax.set_ylim(0, 105); ax.grid(True, alpha=0.25); ax.legend(frameon=True, fontsize=8.4)

    ax = axes[1]
    for m in methods:
        sub = [r for r in records if r["method"] == m]
        xs = [r["seq_len"] for r in sub]
        ys = np.array([r["nll_mean"] for r in sub])
        sd = np.array([r["nll_std"] for r in sub])
        ax.plot(xs, ys, color=colors[m], marker=markers[m], lw=2.1, label=m)
        ax.fill_between(xs, ys - sd, ys + sd, color=colors[m], alpha=0.14)
    ax.set_xscale("log", base=2); ax.set_xticks(lengths); ax.set_xticklabels([str(x) for x in lengths])
    ax.set_title("Target Retrieval NLL (lower is better)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Context Length L (log2)"); ax.set_ylabel("Target NLL (nats)")
    ax.grid(True, alpha=0.25); ax.legend(frameon=True, fontsize=8.4)

    ax = axes[2]
    for m in methods:
        sub = [r for r in records if r["method"] == m]
        xs = [r["seq_len"] for r in sub]
        ys = np.array([r["norm_entropy_mean"] for r in sub])
        sd = np.array([r["norm_entropy_std"] for r in sub])
        ax.plot(xs, ys, color=colors[m], marker=markers[m], lw=2.1, label=m)
        ax.fill_between(xs, np.clip(ys - sd, 0, 1), np.clip(ys + sd, 0, 1), color=colors[m], alpha=0.14)
    ax.set_xscale("log", base=2); ax.set_xticks(lengths); ax.set_xticklabels([str(x) for x in lengths])
    ax.set_title("Normalized Attention Entropy (H / ln L)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Context Length L (log2)"); ax.set_ylabel("Normalized Entropy (0-1)")
    ax.set_ylim(0, 1.05); ax.grid(True, alpha=0.25); ax.legend(frameon=True, fontsize=8.4)

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "pos_extrap_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P02 V2 benchmark")
    for r in records:
        if r["seq_len"] in (64, 512):
            print(f"  [L={r['seq_len']:3d}] {r['method']:10s} acc={100*r['acc_mean']:5.1f}% nll={r['nll_mean']:.2f} normH={r['norm_entropy_mean']:.3f}")


if __name__ == "__main__":
    main()
