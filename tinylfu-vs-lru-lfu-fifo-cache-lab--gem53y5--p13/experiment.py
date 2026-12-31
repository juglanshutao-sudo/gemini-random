#!/usr/bin/env python3
"""P13 Exploratory R&D: W-TinyLFU Cache Eviction vs LRU, LFU-Aging & FIFO.

Falsifiable Hypothesis:
  On scan-polluted Zipfian workloads (Regime 1: Zipf alpha=1.1 + 35% one-hit sequential scans)
  and stationary skewed workloads (Regime 2: Zipf alpha=1.0), W-TinyLFU (5% Window LRU +
  95% SLRU Main [25% probation / 75% protected] + 4-bit 4x512 CMS [~1 KB metadata]) achieves a statistically significantly
  higher cache hit rate (paired t-test df=11, |t| > 2.201) than LRU, LFU-Aging, and FIFO,
  while on abrupt working-set phase shifts (Regime 3: hot set swaps completely every 2,000 ops),
  pure LRU adapts faster or matches W-TinyLFU due to sketch/LFU frequency inertia.
"""
from __future__ import annotations

import json
import math
import random
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
T_CRIT = 2.201


class LRUCache:
    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.od: OrderedDict[int, bool] = OrderedDict()

    def access(self, key: int) -> bool:
        if key in self.od:
            self.od.move_to_end(key)
            return True
        if len(self.od) >= self.cap:
            self.od.popitem(last=False)
        self.od[key] = True
        assert len(self.od) <= self.cap
        return False


class FIFOCache:
    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.od: OrderedDict[int, bool] = OrderedDict()

    def access(self, key: int) -> bool:
        if key in self.od:
            return True
        if len(self.od) >= self.cap:
            self.od.popitem(last=False)
        self.od[key] = True
        assert len(self.od) <= self.cap
        return False


class LFUAgingCache:
    """LFU with periodic counter halving (aging) and LRU tie-break."""
    def __init__(self, cap: int, reset_interval: int) -> None:
        self.cap = cap
        self.reset_interval = reset_interval
        self.ops = 0
        self.freq: Dict[int, int] = {}
        self.recency: Dict[int, int] = {}

    def access(self, key: int) -> bool:
        self.ops += 1
        if self.ops % self.reset_interval == 0:
            for k in self.freq:
                self.freq[k] >>= 1
        if key in self.freq:
            self.freq[key] += 1
            self.recency[key] = self.ops
            return True
        if len(self.freq) >= self.cap:
            victim = min(self.freq.keys(), key=lambda k: (self.freq[k], self.recency[k]))
            del self.freq[victim]
            del self.recency[victim]
        self.freq[key] = 1
        self.recency[key] = self.ops
        assert len(self.freq) <= self.cap
        return False


class CountMinSketch4Bit:
    def __init__(self, width: int, depth: int = 4, reset_window: int = 2000) -> None:
        self.width = width
        self.depth = depth
        self.reset_window = reset_window
        self.table = [[0] * width for _ in range(depth)]
        self.adds = 0
        self.salts = [0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D, 0x27D4EB2F]

    def _idx(self, key: int, d: int) -> int:
        x = ((key ^ self.salts[d]) * 0x45D9F3B) & 0xFFFFFFFF
        x = ((x >> 16) ^ x) & 0xFFFFFFFF
        return x % self.width

    def increment(self, key: int) -> None:
        self.adds += 1
        for d in range(self.depth):
            i = self._idx(key, d)
            if self.table[d][i] < 15:
                self.table[d][i] += 1
        if self.adds >= self.reset_window:
            for d in range(self.depth):
                row = self.table[d]
                for i in range(self.width):
                    row[i] >>= 1
            self.adds = 0

    def estimate(self, key: int) -> int:
        return min(self.table[d][self._idx(key, d)] for d in range(self.depth))


class WTinyLFUCache:
    """Window LRU (5%) + SLRU Main (25% probation, 75% protected) + 4-bit CMS admission."""
    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.win_cap = max(2, int(round(cap * 0.05)))
        main_cap = cap - self.win_cap
        self.prob_cap = max(2, int(round(main_cap * 0.25)))
        self.prot_cap = main_cap - self.prob_cap
        self.window: OrderedDict[int, bool] = OrderedDict()
        self.probation: OrderedDict[int, bool] = OrderedDict()
        self.protected: OrderedDict[int, bool] = OrderedDict()
        self.sketch = CountMinSketch4Bit(width=max(256, cap * 4), depth=4, reset_window=cap * 10)

    def _total(self) -> int:
        return len(self.window) + len(self.probation) + len(self.protected)

    def access(self, key: int) -> bool:
        self.sketch.increment(key)
        if key in self.window:
            self.window.move_to_end(key)
            return True
        if key in self.protected:
            self.protected.move_to_end(key)
            return True
        if key in self.probation:
            del self.probation[key]
            self.protected[key] = True
            if len(self.protected) > self.prot_cap:
                demoted, _ = self.protected.popitem(last=False)
                self.probation[demoted] = True
            assert self._total() <= self.cap
            return True

        # Miss: insert into window
        self.window[key] = True
        if len(self.window) > self.win_cap:
            cand, _ = self.window.popitem(last=False)
            if len(self.probation) + len(self.protected) < (self.prob_cap + self.prot_cap):
                self.probation[cand] = True
            else:
                # TinyLFU admission duel against probation LRU victim
                if self.probation:
                    victim = next(iter(self.probation))
                else:
                    victim = next(iter(self.protected))
                if self.sketch.estimate(cand) >= self.sketch.estimate(victim):
                    if victim in self.probation:
                        del self.probation[victim]
                    else:
                        del self.protected[victim]
                    self.probation[cand] = True
        assert self._total() <= self.cap
        return False


def gen_workload(regime: str, seed: int, ops: int = 8000) -> List[int]:
    rng = random.Random(seed)
    if regime == "zipf_plus_scan":
        # 1000 hot universe keys (Zipf 1.1) + 35% one-hit sequential scan burst
        n_keys = 1000
        weights = [1.0 / ((k + 1) ** 1.1) for k in range(n_keys)]
        trace = []
        scan_id = 100_000
        for _ in range(ops):
            if rng.random() < 0.35:
                trace.append(scan_id)
                scan_id += 1
            else:
                trace.append(rng.choices(range(n_keys), weights=weights, k=1)[0])
        return trace
    elif regime == "stationary_zipf":
        n_keys = 1200
        weights = [1.0 / ((k + 1) ** 1.0) for k in range(n_keys)]
        return rng.choices(range(n_keys), weights=weights, k=ops)
    elif regime == "abrupt_phase_shift":
        # Every 2,000 ops, working set shifts completely to disjoint 140-key uniform hot set
        trace = []
        for phase in range(4):
            base = phase * 500
            for _ in range(ops // 4):
                trace.append(base + rng.randrange(140))
        return trace
    raise ValueError(regime)


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    md = sum(diffs) / len(diffs)
    vd = sum((d - md) ** 2 for d in diffs) / (len(diffs) - 1)
    se = math.sqrt(vd / len(diffs)) if vd > 0 else 1e-12
    return md, md / se


def main() -> None:
    CAP = 128
    regimes = ["zipf_plus_scan", "stationary_zipf", "abrupt_phase_shift"]
    results: Dict[str, Dict] = {}

    for reg in regimes:
        hits: Dict[str, List[float]] = {"W-TinyLFU": [], "LRU": [], "LFU-Aging": [], "FIFO": []}
        for seed in SEEDS:
            trace = gen_workload(reg, seed * 37 + regimes.index(reg) * 13, ops=8000)
            caches = {
                "W-TinyLFU": WTinyLFUCache(CAP),
                "LRU": LRUCache(CAP),
                "LFU-Aging": LFUAgingCache(CAP, reset_interval=CAP * 10),
                "FIFO": FIFOCache(CAP),
            }
            for name, c in caches.items():
                h = sum(1 for k in trace if c.access(k))
                hits[name].append(h / len(trace) * 100.0)
        summary = {k: {"mean": round(float(np.mean(v)), 3), "std": round(float(np.std(v, ddof=1)), 3)} for k, v in hits.items()}
        tests = {}
        for base in ("LRU", "LFU-Aging", "FIFO"):
            md, tval = paired_t(hits["W-TinyLFU"], hits[base])
            tests[f"WTinyLFU_vs_{base}"] = {
                "mean_diff_pct": round(md, 3),
                "t_stat": round(tval, 3),
                "sig_005": abs(tval) > T_CRIT,
            }
        results[reg] = {"summary": summary, "paired_t_df11": tests}

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.5), dpi=160)
    names = ["W-TinyLFU", "LRU", "LFU-Aging", "FIFO"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    titles = {
        "zipf_plus_scan": "Regime 1: Zipf + 35% Scan Pollution",
        "stationary_zipf": "Regime 2: Stationary Zipf (a=1.0)",
        "abrupt_phase_shift": "Regime 3: Abrupt Working-Set Shift",
    }
    for ax, reg in zip(axes, regimes):
        means = [results[reg]["summary"][n]["mean"] for n in names]
        stds = [results[reg]["summary"][n]["std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=colors, edgecolor="#222", linewidth=0.7)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, min(105.0, ymax * 1.22))
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=8.8)
        ax.set_title(titles[reg], fontsize=10.3, fontweight="bold")
        ax.set_ylabel("Cache Hit Rate (%, Higher = Better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.025, f"{m:.1f}%",
                    ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    fig.suptitle("P13: W-TinyLFU vs LRU, LFU-Aging & FIFO (12 Seeds, Cap=128, 8000 ops)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
