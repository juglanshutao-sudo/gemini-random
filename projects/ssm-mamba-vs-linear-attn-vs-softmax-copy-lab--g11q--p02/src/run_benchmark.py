"""V2 Benchmark: Zero-Oracle Sequence Mixing Lab (10 seeds, warmed, shared legend, chance baseline)."""
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from seq_mixing import (
    generate_selective_copy_embeddings,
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
    n_seeds = 10
    batch_size = 30

    # Warmup
    Xk, Xv, Qs, Ve, tg, wg = generate_selective_copy_embeddings(10, 32, 6, vocab_size, d_model, seed=999)
    eval_softmax_attention(Xk, Xv, Qs, Ve, tg)
    eval_linear_attention(Xk, Xv, Qs, Ve, tg)
    eval_fixed_ssm(Xk, Xv, Qs, Ve, tg)
    eval_selective_ssm(Xk, Xv, Qs, Ve, tg, wg)

    methods = ["SoftmaxAttn", "LinearAttn", "FixedSSM", "SelectiveSSM"]

    # 1. Distractor length scaling (n_slots=6, L in [16..256], 10 seeds)
    lengths = [16, 32, 64, 128, 256]
    len_results = {m: [] for m in methods}
    time_results = {m: [] for m in methods}
    for L in lengths:
        accs = {m: [] for m in methods}
        times = {m: [] for m in methods}
        for s in range(n_seeds):
            Xk, Xv, Qs, Ve, tg, wg = generate_selective_copy_embeddings(batch_size, L, 6, vocab_size, d_model, seed=10 + s)
            for name, fn in [
                ("SoftmaxAttn", lambda: eval_softmax_attention(Xk, Xv, Qs, Ve, tg)),
                ("LinearAttn", lambda: eval_linear_attention(Xk, Xv, Qs, Ve, tg)),
                ("FixedSSM", lambda: eval_fixed_ssm(Xk, Xv, Qs, Ve, tg)),
                ("SelectiveSSM", lambda: eval_selective_ssm(Xk, Xv, Qs, Ve, tg, wg)),
            ]:
                t0 = time.perf_counter()
                a = fn()
                times[name].append((time.perf_counter() - t0) * 1e3)
                accs[name].append(a)
        for m in methods:
            len_results[m].append({"L": L, "mean": float(np.mean(accs[m])), "sd": float(np.std(accs[m], ddof=1))})
            time_results[m].append({
                "L": L,
                "median": float(np.median(times[m])),
                "p25": float(np.percentile(times[m], 25)),
                "p75": float(np.percentile(times[m], 75)),
            })

    # 2. Fixed-state capacity saturation with constant distractor ratio (L = 4 * K, K in [4..48], d=32, 10 seeds)
    slots_list = [4, 8, 16, 24, 32, 48]
    cap_results = {m: [] for m in methods}
    for k in slots_list:
        accs = {m: [] for m in methods}
        for s in range(n_seeds):
            Xk, Xv, Qs, Ve, tg, wg = generate_selective_copy_embeddings(batch_size, 4 * k, k, vocab_size, d_model, seed=50 + s)
            accs["SoftmaxAttn"].append(eval_softmax_attention(Xk, Xv, Qs, Ve, tg))
            accs["LinearAttn"].append(eval_linear_attention(Xk, Xv, Qs, Ve, tg))
            accs["FixedSSM"].append(eval_fixed_ssm(Xk, Xv, Qs, Ve, tg))
            accs["SelectiveSSM"].append(eval_selective_ssm(Xk, Xv, Qs, Ve, tg, wg))
        for m in methods:
            cap_results[m].append({"slots": k, "mean": float(np.mean(accs[m])), "sd": float(np.std(accs[m], ddof=1))})

    metrics = {"length_scaling": len_results, "runtime_ms": time_results, "capacity_scaling": cap_results}
    (out_dir / "seq_mixing_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 3-panel plot with shared top legend so ZERO curves/bars are occluded
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2), dpi=160)
    styles = {
        "SoftmaxAttn": ("o-", "#d62728", 2.8, 0.55),
        "LinearAttn": ("s--", "#ff7f0e", 2.0, 0.95),
        "FixedSSM": ("^-.", "#1f77b4", 2.0, 0.95),
        "SelectiveSSM": ("D:", "#2ca02c", 2.1, 1.0),
    }

    ax = axes[0]
    for m, (fmt, col, lw, alp) in styles.items():
        xs = [r["L"] for r in len_results[m]]
        ys = [r["mean"] * 100 for r in len_results[m]]
        es = [r["sd"] * 100 for r in len_results[m]]
        ax.errorbar(xs, ys, yerr=es, fmt=fmt, color=col, lw=lw, alpha=alp, capsize=3, label=m)
    ax.axhline(100.0 / vocab_size, color="#666", ls="--", lw=1.1, label="Chance (8.3%)")
    ax.set_xscale("log", base=2)
    ax.set_xticks(lengths)
    ax.set_xticklabels([str(x) for x in lengths])
    ax.set_ylim(0, 108)
    ax.set_xlabel("Sequence Length L (6 Signal Tokens + Distractors)")
    ax.set_ylabel("Recall Accuracy (% +/- 1 SD)")
    ax.set_title("Selective Copying vs Distractor Length")
    ax.grid(True, alpha=0.3)

    ax = axes[1]
    for m, (fmt, col, lw, alp) in styles.items():
        xs = [r["slots"] for r in cap_results[m]]
        ys = [r["mean"] * 100 for r in cap_results[m]]
        es = [r["sd"] * 100 for r in cap_results[m]]
        ax.errorbar(xs, ys, yerr=es, fmt=fmt, color=col, lw=lw, alpha=alp, capsize=3)
    ax.axvline(d_model, color="#444", ls=":", lw=1.4)
    ax.annotate("State dim d=32", xy=(d_model, 16), xytext=(d_model + 2, 16), fontsize=8.5, color="#333")
    ax.axhline(100.0 / vocab_size, color="#666", ls="--", lw=1.1)
    ax.set_ylim(0, 108)
    ax.set_xlabel("Stored Key-Value Slots K (Constant 4:1 Len Ratio)")
    ax.set_ylabel("Recall Accuracy (% +/- 1 SD)")
    ax.set_title("Fixed-State Capacity Saturation (d=32)")
    ax.grid(True, alpha=0.3)

    ax = axes[2]
    for m, (fmt, col, lw, alp) in styles.items():
        xs = [r["L"] for r in time_results[m]]
        med = [r["median"] for r in time_results[m]]
        p25 = [r["p25"] for r in time_results[m]]
        p75 = [r["p75"] for r in time_results[m]]
        ax.plot(xs, med, fmt, color=col, lw=lw, alpha=0.95)
        ax.fill_between(xs, p25, p75, color=col, alpha=0.14)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(lengths)
    ax.set_xticklabels([str(x) for x in lengths])
    ax.set_xlabel("Sequence Length L")
    ax.set_ylabel("Batch Wall Time (ms, median & IQR, log)")
    ax.set_title("Vectorized Execution Time (30 seqs)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=5, fontsize=8.8, frameon=True)
    fig.suptitle("Sequence Mixing Lab (V2, Zero-Oracle Input Gate): 10 Seeds, d=32, Vocab=12", fontsize=12.2, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(out_dir / "seq_mixing_benchmark.png")
    plt.close(fig)
    print("P02 V2 complete: L=256 SelectiveSSM=", round(len_results["SelectiveSSM"][-1]["mean"], 4), "FixedSSM=", round(len_results["FixedSSM"][-1]["mean"], 4))


if __name__ == "__main__":
    run_bench()
