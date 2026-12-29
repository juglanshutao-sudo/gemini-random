#!/usr/bin/env python3
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = pathlib.Path(__file__).resolve().parents[1]
data = json.loads((root / "evidence" / "lora_results.json").read_text())
summary = data["low_rank_shift"]["summary"]
ft = [r for r in summary if r["method"] == "full_ft"][0]
van = [r for r in summary if r["method"] == "vanilla_lora"]
pis = [r for r in summary if r["method"] == "pissa"]
spc = [r for r in summary if r["method"] == "spectral_lora"]
ranks = [r["rank"] for r in van]

plt.rcParams.update({"figure.facecolor": "#0f1419", "axes.facecolor": "#151c24",
                     "axes.edgecolor": "#304050", "axes.labelcolor": "#e6edf3",
                     "xtick.color": "#9fb0c0", "ytick.color": "#9fb0c0",
                     "text.color": "#e6edf3", "grid.color": "#263340"})

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
ax1.errorbar(ranks, [r["task_b_acc_mean"] for r in van], yerr=[r["task_b_acc_std"] for r in van], fmt="o-", color="#38bdf8", label="Vanilla LoRA (rsLoRA)", lw=2)
ax1.errorbar(ranks, [r["task_b_acc_mean"] for r in pis], yerr=[r["task_b_acc_std"] for r in pis], fmt="^-", color="#34d399", label="PiSSA (Weight-SVD)", lw=2)
ax1.errorbar(ranks, [r["task_b_acc_mean"] for r in spc], yerr=[r["task_b_acc_std"] for r in spc], fmt="s-", color="#a855f7", label="Spectral-LoRA (Grad-SVD)", lw=2)
ax1.axhline(ft["task_b_acc_mean"], ls="--", color="#f59e0b", label=f"Full FT ({ft['task_b_acc_mean']:.3f})")
ax1.set_title("Task-B Test Accuracy vs Rank (5 Seeds, Val-Selected LR)")
ax1.set_xlabel("LoRA Rank r (Matched Params)"); ax1.set_ylabel("Task-B Test Accuracy"); ax1.set_xticks(ranks); ax1.grid(True, alpha=0.4); ax1.legend(fontsize=8)

ax2.plot(ranks, [r["steps_to_70_mean"] for r in van], "o-", color="#38bdf8", label="Vanilla LoRA", lw=2)
ax2.plot(ranks, [r["steps_to_70_mean"] for r in pis], "^-", color="#34d399", label="PiSSA (Weight-SVD)", lw=2)
ax2.plot(ranks, [r["steps_to_70_mean"] for r in spc], "s-", color="#a855f7", label="Spectral-LoRA (Grad-SVD)", lw=2)
ax2.axhline(ft["steps_to_70_mean"], ls="--", color="#f59e0b", label=f"Full FT ({ft['steps_to_70_mean']:.1f} st)")
ax2.set_title("Convergence Speed: Steps to 70% Val Acc (Lower = Faster)")
ax2.set_xlabel("LoRA Rank r"); ax2.set_ylabel("Steps to 70% Val Acc"); ax2.set_xticks(ranks); ax2.grid(True, alpha=0.4); ax2.legend(fontsize=8)
fig.tight_layout()
fig.savefig(root / "evidence" / "lora_rank_tradeoff.png", dpi=150)
plt.close(fig)
print("P02 plot updated.")
