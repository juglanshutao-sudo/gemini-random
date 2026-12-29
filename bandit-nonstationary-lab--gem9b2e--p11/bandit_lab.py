#!/usr/bin/env python3
"""
Bandit Non-Stationary Lab (P11 - Exploratory R&D)
Controlled comparison of stationary (UCB1, Thompson Sampling) vs. forgetting
(Discounted-UCB, Sliding-Window TS, Discounted TS) multi-armed bandit algorithms
across stationary, abrupt-changepoint, and sinusoidal-drift environments.
"""
import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


class BanditEnv:
    """K-armed Bernoulli bandit supporting stationary, abrupt, and sinusoidal regimes."""

    def __init__(self, k: int, horizon: int, regime: str, seed: int):
        self.k = k
        self.horizon = horizon
        self.regime = regime
        self.rng = np.random.default_rng(seed)
        self.probs_schedule = self._build_schedule()

    def _build_schedule(self) -> np.ndarray:
        sched = np.zeros((self.horizon, self.k), dtype=np.float64)
        if self.regime == "stationary":
            base = self.rng.uniform(0.15, 0.68, size=self.k)
            base[self.rng.integers(0, self.k)] = 0.88
            sched[:] = base
        elif self.regime == "abrupt_switch":
            seg = self.horizon // 4
            prev_best = -1
            for s in range(4):
                start = s * seg
                end = self.horizon if s == 3 else (s + 1) * seg
                base = self.rng.uniform(0.15, 0.50, size=self.k)
                candidates = [i for i in range(self.k) if i != prev_best]
                best = int(self.rng.choice(candidates))
                prev_best = best
                base[best] = 0.88
                sched[start:end] = base
        elif self.regime == "sinusoidal_drift":
            t = np.arange(self.horizon)[:, None]
            phases = np.linspace(0, 2 * np.pi, self.k, endpoint=False)[None, :]
            freqs = (2 * np.pi / 700.0) * (1.0 + 0.15 * self.rng.uniform(-1, 1, size=(1, self.k)))
            sched = 0.50 + 0.36 * np.sin(freqs * t + phases)
        else:
            raise ValueError(f"Unknown regime: {self.regime}")
        return np.clip(sched, 0.02, 0.98)

    def pull(self, t: int, arm: int) -> Tuple[float, float]:
        p = float(self.probs_schedule[t, arm])
        reward = 1.0 if self.rng.random() < p else 0.0
        opt = float(np.max(self.probs_schedule[t]))
        regret = opt - p
        return reward, regret


class UCB1:
    """Standard Auer et al. (2002) UCB1 for Bernoulli rewards (c = sqrt(2)/2 = 0.707)."""

    def __init__(self, k: int, c: float = 0.707, seed: int = 0):
        self.k = k
        self.c = c
        self.counts = np.zeros(k, dtype=np.float64)
        self.sums = np.zeros(k, dtype=np.float64)
        self.t = 0

    def select(self) -> int:
        self.t += 1
        zero = np.where(self.counts == 0)[0]
        if len(zero) > 0:
            return int(zero[0])
        means = self.sums / self.counts
        bonus = self.c * np.sqrt(np.log(self.t) / self.counts)
        return int(np.argmax(means + bonus))

    def update(self, arm: int, reward: float) -> None:
        self.counts[arm] += 1.0
        self.sums[arm] += reward


class ThompsonSampling:
    def __init__(self, k: int, seed: int = 0):
        self.k = k
        self.alpha = np.ones(k, dtype=np.float64)
        self.beta = np.ones(k, dtype=np.float64)
        self.rng = np.random.default_rng(seed + 1009)

    def select(self) -> int:
        samples = self.rng.beta(self.alpha, self.beta)
        return int(np.argmax(samples))

    def update(self, arm: int, reward: float) -> None:
        self.alpha[arm] += reward
        self.beta[arm] += (1.0 - reward)


class DiscountedUCB:
    """Garivier & Moulines (2011) Discounted-UCB."""

    def __init__(self, k: int, gamma: float = 0.995, c: float = 0.55, seed: int = 0):
        self.k = k
        self.gamma = gamma
        self.c = c
        self.counts = np.zeros(k, dtype=np.float64)
        self.sums = np.zeros(k, dtype=np.float64)
        self.t = 0

    def select(self) -> int:
        self.t += 1
        if self.t <= self.k:
            return self.t - 1
        n_total = max(float(np.sum(self.counts)), 2.0)
        safe_n = np.maximum(self.counts, 1e-6)
        means = self.sums / safe_n
        bonus = self.c * np.sqrt(np.log(n_total) / safe_n)
        return int(np.argmax(means + bonus))

    def update(self, arm: int, reward: float) -> None:
        self.counts *= self.gamma
        self.sums *= self.gamma
        self.counts[arm] += 1.0
        self.sums[arm] += reward


class SlidingWindowTS:
    """Sliding-Window Thompson Sampling (Trovo et al. 2020) maintaining last W pulls."""

    def __init__(self, k: int, window: int = 200, seed: int = 0):
        self.k = k
        self.window = window
        self.history: List[Tuple[int, float]] = []
        self.alpha = np.ones(k, dtype=np.float64)
        self.beta = np.ones(k, dtype=np.float64)
        self.rng = np.random.default_rng(seed + 2027)

    def select(self) -> int:
        samples = self.rng.beta(np.maximum(self.alpha, 1.0), np.maximum(self.beta, 1.0))
        return int(np.argmax(samples))

    def update(self, arm: int, reward: float) -> None:
        self.history.append((arm, reward))
        self.alpha[arm] += reward
        self.beta[arm] += (1.0 - reward)
        if len(self.history) > self.window:
            old_arm, old_rew = self.history.pop(0)
            self.alpha[old_arm] -= old_rew
            self.beta[old_arm] -= (1.0 - old_rew)


class DiscountedTS:
    """Discounted Thompson Sampling (Raj & Kalyani 2017): smooth exponential posterior decay."""

    def __init__(self, k: int, gamma: float = 0.992, seed: int = 0):
        self.k = k
        self.gamma = gamma
        self.S = np.zeros(k, dtype=np.float64)
        self.F = np.zeros(k, dtype=np.float64)
        self.rng = np.random.default_rng(seed + 3037)

    def select(self) -> int:
        samples = self.rng.beta(self.S + 1.0, self.F + 1.0)
        return int(np.argmax(samples))

    def update(self, arm: int, reward: float) -> None:
        self.S *= self.gamma
        self.F *= self.gamma
        self.S[arm] += reward
        self.F[arm] += (1.0 - reward)


def make_agent(name: str, k: int, seed: int):
    if name == "UCB1":
        return UCB1(k, seed=seed)
    if name == "ThompsonSampling":
        return ThompsonSampling(k, seed=seed)
    if name == "DiscountedUCB":
        return DiscountedUCB(k, gamma=0.995, c=0.55, seed=seed)
    if name == "SlidingWindowTS":
        return SlidingWindowTS(k, window=200, seed=seed)
    if name == "DiscountedTS":
        return DiscountedTS(k, gamma=0.992, seed=seed)
    raise ValueError(f"Unknown agent: {name}")


def paired_bootstrap_ci(diffs: np.ndarray, n_boot: int = 2000, seed: int = 42) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(diffs)
    means = np.empty(n_boot, dtype=np.float64)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        means[i] = np.mean(diffs[idx])
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def measure_post_switch_recovery(regrets: np.ndarray, horizon: int) -> float:
    """Average steps after each abrupt changepoint until rolling 20-step regret < 0.12."""
    seg = horizon // 4
    latencies = []
    for s in (1, 2, 3):
        start = s * seg
        end = min(start + seg, horizon)
        found = end - start
        for offset in range(0, end - start - 20):
            if float(np.mean(regrets[start + offset : start + offset + 20])) < 0.12:
                found = offset
                break
        latencies.append(found)
    return float(np.mean(latencies))


def run_benchmark(k: int = 8, horizon: int = 2000, seeds: List[int] = None) -> Dict:
    if seeds is None:
        seeds = [11, 22, 33, 44, 55]
    regimes = ["stationary", "abrupt_switch", "sinusoidal_drift"]
    agents = ["UCB1", "ThompsonSampling", "DiscountedUCB", "SlidingWindowTS", "DiscountedTS"]
    stationary_agents = ["UCB1", "ThompsonSampling"]
    forgetting_agents = ["DiscountedUCB", "SlidingWindowTS", "DiscountedTS"]

    results = {
        "config": {"k": k, "horizon": horizon, "seeds": seeds, "regimes": regimes, "agents": agents},
        "regimes": {},
        "curves": {},
    }

    for regime in regimes:
        reg_data = {a: {"final_regrets": [], "recovery_steps": []} for a in agents}
        curves = {a: np.zeros((len(seeds), horizon), dtype=np.float64) for a in agents}
        for si, seed in enumerate(seeds):
            for agent_name in agents:
                env = BanditEnv(k=k, horizon=horizon, regime=regime, seed=seed)
                agent = make_agent(agent_name, k=k, seed=seed)
                step_regrets = np.zeros(horizon, dtype=np.float64)
                for t in range(horizon):
                    arm = agent.select()
                    rew, reg = env.pull(t, arm)
                    agent.update(arm, rew)
                    step_regrets[t] = reg
                cum = np.cumsum(step_regrets)
                curves[agent_name][si] = cum
                reg_data[agent_name]["final_regrets"].append(float(cum[-1]))
                if regime == "abrupt_switch":
                    reg_data[agent_name]["recovery_steps"].append(
                        measure_post_switch_recovery(step_regrets, horizon)
                    )

        summary_reg = {}
        for a in agents:
            vals = np.array(reg_data[a]["final_regrets"])
            entry = {
                "mean_regret": round(float(np.mean(vals)), 2),
                "std_regret": round(float(np.std(vals, ddof=1)), 2),
                "per_seed": [round(v, 2) for v in reg_data[a]["final_regrets"]],
            }
            if regime == "abrupt_switch":
                rec = np.array(reg_data[a]["recovery_steps"])
                entry["mean_recovery_steps"] = round(float(np.mean(rec)), 1)
            summary_reg[a] = entry

        best_stat_name = min(stationary_agents, key=lambda a: summary_reg[a]["mean_regret"])
        best_forg_name = min(forgetting_agents, key=lambda a: summary_reg[a]["mean_regret"])
        stat_vals = np.array(reg_data[best_stat_name]["final_regrets"])
        forg_vals = np.array(reg_data[best_forg_name]["final_regrets"])
        rel_reduction = (stat_vals - forg_vals) / np.maximum(stat_vals, 1e-9) * 100.0
        ci_lo, ci_hi = paired_bootstrap_ci(rel_reduction)

        # Also compute paired TS vs DiscountedTS directly
        ts_vals = np.array(reg_data["ThompsonSampling"]["final_regrets"])
        dts_vals = np.array(reg_data["DiscountedTS"]["final_regrets"])
        dts_vs_ts = (ts_vals - dts_vals) / np.maximum(ts_vals, 1e-9) * 100.0
        dts_lo, dts_hi = paired_bootstrap_ci(dts_vs_ts)

        summary_reg["comparison"] = {
            "best_stationary": best_stat_name,
            "best_forgetting": best_forg_name,
            "mean_reduction_pct": round(float(np.mean(rel_reduction)), 2),
            "bootstrap_95ci_pct": [round(ci_lo, 2), round(ci_hi, 2)],
            "discounted_ts_vs_ts_pct": round(float(np.mean(dts_vs_ts)), 2),
            "discounted_ts_vs_ts_95ci_pct": [round(dts_lo, 2), round(dts_hi, 2)],
        }
        results["regimes"][regime] = summary_reg
        results["curves"][regime] = {a: np.mean(curves[a], axis=0).tolist() for a in agents}

    abrupt_red = results["regimes"]["abrupt_switch"]["comparison"]["mean_reduction_pct"]
    drift_red = results["regimes"]["sinusoidal_drift"]["comparison"]["mean_reduction_pct"]
    dts_abrupt_vs_ts = results["regimes"]["abrupt_switch"]["comparison"]["discounted_ts_vs_ts_pct"]
    dts_drift_vs_ts = results["regimes"]["sinusoidal_drift"]["comparison"]["discounted_ts_vs_ts_pct"]
    stat_overhead = -results["regimes"]["stationary"]["comparison"]["mean_reduction_pct"]
    results["hypothesis_check"] = {
        "best_forgetting_vs_best_stationary_abrupt_pct": abrupt_red,
        "best_forgetting_vs_best_stationary_drift_pct": drift_red,
        "discounted_ts_vs_ts_abrupt_pct": dts_abrupt_vs_ts,
        "discounted_ts_vs_ts_drift_pct": dts_drift_vs_ts,
        "stationary_overhead_pct": round(stat_overhead, 2),
        "meets_abrupt_target_ge_45pct_vs_all": abrupt_red >= 45.0,
        "meets_dts_vs_ts_ge_45pct": (dts_abrupt_vs_ts >= 45.0) and (dts_drift_vs_ts >= 45.0),
        "meets_stationary_overhead_le_15pct": stat_overhead <= 15.0,
    }
    return results


def plot_benchmark(results: Dict, out_path: Path) -> None:
    regimes = ["stationary", "abrupt_switch", "sinusoidal_drift"]
    titles = [
        "Stationary Baseline (Forgetting Tax)",
        "Abrupt Changepoints (Every 500 Steps)",
        "Sinusoidal Reward Drift",
    ]
    colors = {
        "UCB1": "#64748b",
        "ThompsonSampling": "#2563eb",
        "DiscountedUCB": "#d97706",
        "SlidingWindowTS": "#059669",
        "DiscountedTS": "#7c3aed",
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7), dpi=150)
    horizon = results["config"]["horizon"]
    x = np.arange(horizon)

    for ax, reg, title in zip(axes, regimes, titles):
        for agent, col in colors.items():
            y = results["curves"][reg][agent]
            mean_r = results["regimes"][reg][agent]["mean_regret"]
            ax.plot(x, y, label=f"{agent} ({mean_r:.0f})", color=col, linewidth=2.0)
        if reg == "abrupt_switch":
            for cp in (500, 1000, 1500):
                ax.axvline(cp, color="#ef4444", linestyle="--", alpha=0.35, linewidth=1.0)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Step t")
        ax.set_ylabel("Mean Cumulative Dynamic Regret")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8.2, loc="upper left")

    fig.suptitle(
        "Non-Stationary Multi-Armed Bandits (K=8, T=2000, 5 Seeds): Stationary vs. Forgetting",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Non-Stationary Bandit Benchmark")
    parser.add_argument("--horizon", type=int, default=2000)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = run_benchmark(k=args.k, horizon=args.horizon)
    plot_benchmark(results, out_dir / "bandit_benchmark.png")

    compact = {k: v for k, v in results.items() if k != "curves"}
    (out_dir / "summary.json").write_text(json.dumps(compact, indent=2), encoding="utf-8")
    print(json.dumps(compact["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
