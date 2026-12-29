#!/usr/bin/env python3
"""
Q-Learning vs. SARSA vs. Expected SARSA on Cliff Walking (Batch 3 P11 - Exploratory R&D)
Controlled TD-learning study across step sizes alpha in {0.1, 0.3, 0.5, 0.7, 0.9} x 10 seeds,
measuring online episode return, cliff-fall rate, and high-alpha stability.
"""
import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROWS, COLS = 4, 12
START = (3, 0)
GOAL = (3, 11)
ACTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # U, D, L, R


def env_step(state: Tuple[int, int], action: int) -> Tuple[Tuple[int, int], float, bool]:
    r, c = state
    dr, dc = ACTIONS[action]
    nr = max(0, min(ROWS - 1, r + dr))
    nc = max(0, min(COLS - 1, c + dc))
    if nr == 3 and 1 <= nc <= 10:
        return START, -100.0, False  # fell off cliff
    if (nr, nc) == GOAL:
        return GOAL, -1.0, True
    return (nr, nc), -1.0, False


def eps_greedy(Q: np.ndarray, s_idx: int, eps: float, rng: np.random.Generator) -> int:
    if rng.random() < eps:
        return int(rng.integers(0, 4))
    row = Q[s_idx]
    max_v = np.max(row)
    ties = np.where(row == max_v)[0]
    return int(rng.choice(ties))


def run_agent(algo: str, alpha: float, episodes: int, eps: float, seed: int) -> Tuple[np.ndarray, float]:
    rng = np.random.default_rng(seed)
    Q = np.zeros((ROWS * COLS, 4), dtype=np.float64)
    returns = np.zeros(episodes, dtype=np.float64)
    cliff_falls = 0

    for ep in range(episodes):
        s = START
        s_idx = s[0] * COLS + s[1]
        a = eps_greedy(Q, s_idx, eps, rng)
        ep_ret = 0.0
        for _ in range(300):
            ns, rew, done = env_step(s, a)
            if rew == -100.0:
                cliff_falls += 1
            ns_idx = ns[0] * COLS + ns[1]
            na = eps_greedy(Q, ns_idx, eps, rng)
            if done:
                target = rew
            elif algo == "QLearning":
                target = rew + float(np.max(Q[ns_idx]))
            elif algo == "SARSA":
                target = rew + float(Q[ns_idx, na])
            elif algo == "ExpectedSARSA":
                row = Q[ns_idx]
                max_v = np.max(row)
                ties = np.where(row == max_v)[0]
                probs = np.full(4, eps / 4.0)
                probs[ties] += (1.0 - eps) / len(ties)
                target = rew + float(np.dot(probs, row))
            else:
                raise ValueError(f"Unknown algo: {algo}")

            Q[s_idx, a] += alpha * (target - Q[s_idx, a])
            ep_ret += rew
            s, s_idx, a = ns, ns_idx, na
            if done:
                break
        returns[ep] = ep_ret
    return returns, cliff_falls / episodes


def run_benchmark(alphas: List[float] = None, episodes: int = 350, seeds: List[int] = None) -> Dict:
    if alphas is None:
        alphas = [0.1, 0.3, 0.5, 0.7, 0.9]
    if seeds is None:
        seeds = list(range(1, 11))
    algos = ["QLearning", "SARSA", "ExpectedSARSA"]

    res = {"config": {"alphas": alphas, "episodes": episodes, "eps": 0.1, "seeds": seeds}, "by_alpha": {}, "curves_a05": {}}
    for alpha in alphas:
        akey = f"{alpha:.1f}"
        res["by_alpha"][akey] = {}
        for algo in algos:
            all_ret = []
            last100 = []
            falls = []
            for s in seeds:
                r, f = run_agent(algo, alpha, episodes, 0.1, s)
                all_ret.append(r)
                last100.append(float(np.mean(r[-100:])))
                falls.append(f)
            arr = np.array(all_ret)
            res["by_alpha"][akey][algo] = {
                "mean_last100_return": round(float(np.mean(last100)), 2),
                "std_last100_return": round(float(np.std(last100, ddof=1)), 2),
                "mean_overall_return": round(float(np.mean(arr)), 2),
                "mean_cliff_falls_per_ep": round(float(np.mean(falls)), 3),
            }
            if abs(alpha - 0.5) < 1e-6:
                res["curves_a05"][algo] = np.mean(arr, axis=0).tolist()

    # Hypothesis check: ExpectedSARSA beats both QLearning and SARSA in mean_last100 across all alphas >= 0.3
    beats_all = True
    for alpha in [0.3, 0.5, 0.7, 0.9]:
        d = res["by_alpha"][f"{alpha:.1f}"]
        es = d["ExpectedSARSA"]["mean_last100_return"]
        if not (es > d["QLearning"]["mean_last100_return"] and es > d["SARSA"]["mean_last100_return"]):
            beats_all = False
    es_09 = res["by_alpha"]["0.9"]["ExpectedSARSA"]["mean_last100_return"]
    sa_09 = res["by_alpha"]["0.9"]["SARSA"]["mean_last100_return"]
    ql_09 = res["by_alpha"]["0.9"]["QLearning"]["mean_last100_return"]
    res["hypothesis_check"] = {
        "expected_sarsa_dominates_alpha_ge_03": beats_all,
        "alpha_09_returns": {"ExpectedSARSA": es_09, "SARSA": sa_09, "QLearning": ql_09},
        "expected_sarsa_stable_at_alpha_09": es_09 > -30.0,
    }
    return res


def plot_benchmark(results: Dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.7), dpi=150)
    alphas = results["config"]["alphas"]
    colors = {"QLearning": "#dc2626", "SARSA": "#2563eb", "ExpectedSARSA": "#059669"}

    for algo, col in colors.items():
        y = [results["by_alpha"][f"{a:.1f}"][algo]["mean_last100_return"] for a in alphas]
        err = [results["by_alpha"][f"{a:.1f}"][algo]["std_last100_return"] for a in alphas]
        axes[0].errorbar(alphas, y, yerr=err, fmt="o-", color=col, linewidth=2.2, capsize=4, label=algo)
    axes[0].set_title("Asymptotic Online Return vs. Step Size α (10 Seeds)", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Learning Rate α")
    axes[0].set_ylabel("Mean Return (Last 100 Episodes)")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=8.5)

    # Panel 2: Smoothed learning curve at alpha=0.5
    win = 15
    for algo, col in colors.items():
        raw = np.array(results["curves_a05"][algo])
        sm = np.convolve(raw, np.ones(win) / win, mode="valid")
        axes[1].plot(np.arange(len(sm)) + win, sm, color=col, linewidth=2.0, label=algo)
    axes[1].set_title("Smoothed Online Learning Curve (α = 0.5, ε = 0.1)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Episode")
    axes[1].set_ylabel("Rolling 15-Ep Return")
    axes[1].set_ylim(-140, -10)
    axes[1].grid(True, alpha=0.25)
    axes[1].legend(fontsize=8.5)

    fig.suptitle("Cliff Walking TD Control: Q-Learning vs. SARSA vs. Expected SARSA", fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Cliff Walking TD Control Benchmark")
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_benchmark()
    plot_benchmark(res, out_dir / "cliff_benchmark.png")
    compact = {k: v for k, v in res.items() if k != "curves_a05"}
    (out_dir / "summary.json").write_text(json.dumps(compact, indent=2), encoding="utf-8")
    print(json.dumps(compact["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
