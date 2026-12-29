#!/usr/bin/env python3
"""
Epidemic Gossip Dissemination Lab (Batch 3 P15 - Exploratory R&D)
Compares Push, Pull, and Push-Pull epidemic gossip protocols (Demers et al. 1987;
Karp et al. 2000) across N in {64, 128, 256} under 0% and 15% packet loss x 10 seeds,
measuring convergence rounds, message overhead, and tail straggler elimination.
"""
import argparse
import json
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def simulate_gossip(n: int, mode: str, drop_prob: float, seed: int, max_rounds: int = 80) -> Dict:
    rng = np.random.default_rng(seed)
    infected = np.zeros(n, dtype=bool)
    infected[0] = True
    msgs = 0
    history = [1 / n]

    for rnd in range(1, max_rounds + 1):
        next_inf = infected.copy()
        for u in range(n):
            v = int(rng.integers(0, n - 1))
            if v >= u:
                v += 1

            if mode == "push":
                if infected[u]:
                    msgs += 1
                    if rng.random() >= drop_prob:
                        next_inf[v] = True
            elif mode == "pull":
                if not infected[u]:
                    msgs += 1  # request
                    if rng.random() >= drop_prob and infected[v]:
                        msgs += 1  # reply
                        if rng.random() >= drop_prob:
                            next_inf[u] = True
            elif mode == "push_pull":
                msgs += 1  # exchange probe
                if rng.random() >= drop_prob:
                    if infected[u] and not infected[v]:
                        next_inf[v] = True
                    elif infected[v] and not infected[u]:
                        msgs += 1
                        if rng.random() >= drop_prob:
                            next_inf[u] = True
            else:
                raise ValueError(f"Unknown mode: {mode}")

        infected = next_inf
        history.append(float(np.mean(infected)))
        if np.all(infected):
            return {"rounds": rnd, "messages": msgs, "converged": True, "history": history}

    return {"rounds": max_rounds, "messages": msgs, "converged": False, "history": history}


def run_benchmark(sizes: List[int] = None, seeds: List[int] = None) -> Dict:
    if sizes is None:
        sizes = [64, 128, 256]
    if seeds is None:
        seeds = list(range(1, 11))
    modes = ["push", "pull", "push_pull"]
    res = {"config": {"sizes": sizes, "seeds": seeds, "modes": modes}, "clean": {}, "loss_15pct": {}}

    for regime, drop in [("clean", 0.0), ("loss_15pct", 0.15)]:
        for n in sizes:
            res[regime][str(n)] = {}
            for m in modes:
                runs = [simulate_gossip(n, m, drop, s * 1000 + n) for s in seeds]
                res[regime][str(n)][m] = {
                    "mean_rounds": round(float(np.mean([r["rounds"] for r in runs])), 2),
                    "std_rounds": round(float(np.std([r["rounds"] for r in runs], ddof=1)), 2),
                    "mean_messages": round(float(np.mean([r["messages"] for r in runs])), 1),
                    "convergence_rate": round(float(np.mean([r["converged"] for r in runs])), 3),
                }

    # Hypothesis check at N=256 under 15% packet loss
    p256 = res["loss_15pct"]["256"]["push"]["mean_rounds"]
    pp256 = res["loss_15pct"]["256"]["push_pull"]["mean_rounds"]
    red_pct = (p256 - pp256) / p256 * 100.0
    res["hypothesis_check"] = {
        "n256_loss15_push_rounds": p256,
        "n256_loss15_push_pull_rounds": pp256,
        "push_pull_round_reduction_pct": round(red_pct, 2),
        "meets_round_reduction_ge_25pct": red_pct >= 25.0,
        "push_pull_100pct_converged": res["loss_15pct"]["256"]["push_pull"]["convergence_rate"] == 1.0,
    }
    return res


def plot_benchmark(results: Dict, out_path: Path) -> None:
    sizes = results["config"]["sizes"]
    modes = [("push", "Push-Only", "#dc2626"), ("pull", "Pull-Only", "#2563eb"), ("push_pull", "Push-Pull", "#059669")]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), dpi=150)

    for ax, reg, title in zip(axes, ["clean", "loss_15pct"], ["Clean Network (0% Loss)", "Lossy Network (15% Packet Drop)"]):
        for m, lbl, col in modes:
            y = [results[reg][str(n)][m]["mean_rounds"] for n in sizes]
            err = [results[reg][str(n)][m]["std_rounds"] for n in sizes]
            ax.errorbar(sizes, y, yerr=err, fmt="o-", color=col, linewidth=2.2, capsize=4, label=lbl)
        ax.set_xticks(sizes)
        ax.set_xlabel("Cluster Size N")
        ax.set_ylabel("Rounds to 100% Dissemination (10 Seeds)")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, alpha=0.25)
        ax.legend()

    fig.suptitle("Epidemic Gossip Protocols: Push vs. Pull vs. Push-Pull Scaling", fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Epidemic Gossip Dissemination Benchmark")
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_benchmark()
    plot_benchmark(res, out_dir / "gossip_benchmark.png")
    (out_dir / "summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
