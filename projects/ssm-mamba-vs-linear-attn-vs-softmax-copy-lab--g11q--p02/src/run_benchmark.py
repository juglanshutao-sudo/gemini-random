"""Benchmark Softmax Attention vs Linear Attention vs Fixed SSM vs Selective SSM."""
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from seq_mixing import (
    generate_selective_copy_batch,
    build_embeddings,
    eval_softmax_attention,
    eval_linear_attention,
    eval_fixed_ssm,
    eval_selective_ssm,
)


def run_bench():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    d_model = 32
    vocab_size = 12

    # 1. Distractor density / sequence length scaling (n_slots=6, L in [16..256], 5 seeds)
    lengths = [16, 32, 64, 128, 256]
    len_results = {m: [] for m in ["SoftmaxAttn", "LinearAttn", "FixedSSM", "SelectiveSSM"]}
    time_results = {m: [] for m in ["SoftmaxAttn", "LinearAttn", "FixedSSM", "SelectiveSSM"]}

    for L in lengths:
        accs = {m: [] for m in len_results}
        times = {m: [] for m in time_results}
        for s in range(5):
            sym, sig, sids, tgt = generate_selective_copy_batch(30, L, 6, vocab_size, seed=10 + s)
            V, Ks, Kn = build_embeddings(sym, sig, sids, vocab_size, 6, d_model, seed=10 + s)
            for name, fn in [
                ("SoftmaxAttn", eval_softmax_attention),
                ("LinearAttn", eval_linear_attention),
                ("FixedSSM", eval_fixed_ssm),
                ("SelectiveSSM", eval_selective_ssm),
            ]:
                t0 = time.perf_counter()
                a = fn(sym, sig, sids, tgt, V, Ks, Kn)
                times[name].append((time.perf_counter() - t0) * 1e3)
                accs[name].append(a)
        for m in len_results:
            len_results[m].append({"L": L, "mean": float(np.mean(accs[m])), "sd": float(np.std(accs[m], ddof=1))})
            time_results[m].append({"L": L, "ms": float(np.median(times[m]))})

    # 2. State capacity saturation (L=96, n_slots in [4, 8, 16, 24, 32, 48], d=32, 5 seeds)
    slots_list = [4, 8, 16, 24, 32, 48]
    cap_results = {m: [] for m in ["SoftmaxAttn", "LinearAttn", "FixedSSM", "SelectiveSSM"]}
    for k in slots_list:
        accs = {m: [] for m in cap_results}
        for s in range(5):
            sym, sig, sids, tgt = generate_selective_copy_batch(25, 96, k, vocab_size, seed=50 + s)
            V, Ks, Kn = build_embeddings(sym, sig, sids, vocab_size, k, d_model, seed=50 + s)
            accs["SoftmaxAttn"].append(eval_softmax_attention(sym, sig, sids, tgt, V, Ks, Kn))
            accs["LinearAttn"].append(eval_linear_attention(sym, sig, sids, tgt, V, Ks, Kn))
            accs["FixedSSM"].append(eval_fixed_ssm(sym, sig, sids, tgt, V, Ks, Kn))
            accs["SelectiveSSM"].append(eval_selective_ssm(sym, sig, sids, tgt, V, Ks, Kn))
        for m in cap_results:
            cap_results[m].append({"slots": k, "mean": float(np.mean(accs[m])), "sd": float(np.std(accs[m], ddof=1))})

    metrics = {"length_scaling": len_results, "runtime_ms": time_results, "capacity_scaling": cap_results}
    (out_dir / "seq_mixing_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    styles = {
        "SoftmaxAttn": ("o-", "#d62728"),
        "LinearAttn": ("s--", "#ff7f0e"),
        "FixedSSM": ("^-.", "#1f77b4"),
        "SelectiveSSM": ("D-", "#2ca02c"),
    }

    ax = axes[0]
    for m, (fmt, col) in styles.items():
        xs = [r["L"] for r in len_results[m]]
        ys = [r["mean"] * 100 for r in len_results[m]]
        es = [r["sd"] * 100 for r in len_results[m]]
        ax.errorbar(xs, ys, yerr=es, fmt=fmt, color=col, lw=2, capsize=3, label=m)
    ax.set_xscale("log", base=2)
    ax.set_ylim(0, 108)
    ax.set_xlabel("Sequence Length L (6 Signal Tokens + Distractors)")
    ax.set_ylabel("Recall Accuracy (% +/- 1 SD)")
    ax.set_title("Selective Copying vs Distractor Length")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="lower left")

    ax = axes[1]
    for m, (fmt, col) in styles.items():
        xs = [r["slots"] for r in cap_results[m]]
        ys = [r["mean"] * 100 for r in cap_results[m]]
        es = [r["sd"] * 100 for r in cap_results[m]]
        ax.errorbar(xs, ys, yerr=es, fmt=fmt, color=col, lw=2, capsize=3, label=m)
    ax.axvline(d_model, color="#555", ls=":", lw=1.2, label=f"State dim d={d_model}")
    ax.set_ylim(0, 108)
    ax.set_xlabel("Number of Stored Key-Value Slots K (L=96)")
    ax.set_ylabel("Recall Accuracy (% +/- 1 SD)")
    ax.set_title("Fixed-State Capacity Saturation (d=32)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="lower left")

    ax = axes[2]
    for m, (fmt, col) in styles.items():
        xs = [r["L"] for r in time_results[m]]
        ys = [r["ms"] for r in time_results[m]]
        ax.plot(xs, ys, fmt, color=col, lw=2, label=m)
    ax.set_xscale("log", base=2)
    ax.set_xlabel("Sequence Length L")
    ax.set_ylabel("Median Batch Time (ms)")
    ax.set_title("Execution Time Scaling (30 seqs)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Sequence Mixing Lab: Softmax Attn vs Linear Attn vs Fixed SSM vs Selective SSM", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "seq_mixing_benchmark.png")
    plt.close(fig)
    print("P02 benchmark complete: L=256 SelectiveSSM=", len_results["SelectiveSSM"][-1]["mean"], "FixedSSM=", len_results["FixedSSM"][-1]["mean"])


if __name__ == "__main__":
    run_bench()
