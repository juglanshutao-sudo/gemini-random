"""Run P02 positional encoding length-extrapolation benchmark and render 3-panel chart."""
from __future__ import annotations
import json
import pathlib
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
    seeds = [0, 1, 2, 3, 4]
    records = []
    for m in methods:
        for L in lengths:
            runs = [evaluate_extrapolation(m, seq_len=L, train_len=64, d_head=32, n_queries=64, seed=s) for s in seeds]
            records.append({
                "method": m,
                "seq_len": L,
                "acc_mean": float(np.mean([r["top1_acc"] for r in runs])),
                "acc_std": float(np.std([r["top1_acc"] for r in runs])),
                "tprob_mean": float(np.mean([r["target_prob"] for r in runs])),
                "entropy_mean": float(np.mean([r["mean_entropy"] for r in runs])),
                "entropy_std": float(np.std([r["mean_entropy"] for r in runs])),
                "norm_entropy_mean": float(np.mean([r["norm_entropy"] for r in runs])),
            })

    (RESULTS_DIR / "pos_extrap_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    colors = {"Sinusoidal": "#e63946", "RoPE": "#f4a261", "YaRN-NTK": "#2a9d8f", "ALiBi": "#1d3557"}
    markers = {"Sinusoidal": "x", "RoPE": "^", "YaRN-NTK": "o", "ALiBi": "s"}

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("Positional Encoding Length Extrapolation (L_train=64 -> L=512, 5 Seeds)", fontsize=13.5, fontweight="bold", y=0.99)

    ax = axes[0]
    for m in methods:
        sub = [r for r in records if r["method"] == m]
        xs = [r["seq_len"] for r in sub]
        ys = [100 * r["acc_mean"] for r in sub]
        sd = [100 * r["acc_std"] for r in sub]
        ax.plot(xs, ys, color=colors[m], marker=markers[m], lw=2.2, label=m)
        ax.fill_between(xs, np.array(ys) - np.array(sd), np.array(ys) + np.array(sd), color=colors[m], alpha=0.14)
    ax.axvline(64, color="#555", ls="--", lw=1.1, label="L_train=64")
    ax.set_title("Associative Recall Top-1 Accuracy (%)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Evaluation Context Length L")
    ax.set_ylabel("Top-1 Retrieval Accuracy (%)")
    ax.set_xticks(lengths)
    ax.set_ylim(0, 105)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.8)

    ax = axes[1]
    for m in methods:
        sub = [r for r in records if r["method"] == m]
        xs = [r["seq_len"] for r in sub]
        ys = [r["tprob_mean"] for r in sub]
        ax.plot(xs, ys, color=colors[m], marker=markers[m], lw=2.2, label=m)
    ax.set_title("Mean Attention Mass on Target Key", fontsize=11, fontweight="bold")
    ax.set_xlabel("Evaluation Context Length L")
    ax.set_ylabel("Target Attention Probability")
    ax.set_xticks(lengths)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.8)

    ax = axes[2]
    for m in methods:
        sub = [r for r in records if r["method"] == m]
        xs = [r["seq_len"] for r in sub]
        ys = [r["entropy_mean"] for r in sub]
        sd = [r["entropy_std"] for r in sub]
        ax.plot(xs, ys, color=colors[m], marker=markers[m], lw=2.2, label=m)
        ax.fill_between(xs, np.array(ys) - np.array(sd), np.array(ys) + np.array(sd), color=colors[m], alpha=0.14)
    ax.set_title("Attention Entropy Drift vs Length", fontsize=11, fontweight="bold")
    ax.set_xlabel("Evaluation Context Length L")
    ax.set_ylabel("Mean Attention Entropy (nats)")
    ax.set_xticks(lengths)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.8)

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "pos_extrap_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P02 V1 benchmark")
    for r in records:
        if r["seq_len"] == 512:
            print(f"  [L=512] {r['method']:10s} acc={100*r['acc_mean']:5.1f}% tprob={r['tprob_mean']:.3f} H={r['entropy_mean']:.2f}")


if __name__ == "__main__":
    main()
