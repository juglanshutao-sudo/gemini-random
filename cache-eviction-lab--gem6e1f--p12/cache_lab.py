#!/usr/bin/env python3
"""Cache Eviction Policy Lab — FIFO vs LRU vs LFU vs 2Q (Batch 4 P12 - Exploratory R&D)
Refutable Hypothesis:
  On scan-polluted Zipfian workloads (hot working set + periodic one-hit-wonder sequential scans),
  scan-resistant policies (2Q and LFU) achieve >= 8 percentage points higher hit rate than LRU
  at moderate cache sizes (capacity = 128), while under shifting-hotspot workloads LRU adapts
  faster than pure LFU (whose stale frequency counts resist eviction).
"""
from __future__ import annotations

import json
from collections import OrderedDict, defaultdict
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


class FIFOCache:
    def __init__(self, cap: int):
        self.cap = cap
        self.d: OrderedDict[int, None] = OrderedDict()

    def access(self, k: int) -> bool:
        if k in self.d:
            return True
        if len(self.d) >= self.cap:
            self.d.popitem(last=False)
        self.d[k] = None
        return False


class LRUCache:
    def __init__(self, cap: int):
        self.cap = cap
        self.d: OrderedDict[int, None] = OrderedDict()

    def access(self, k: int) -> bool:
        if k in self.d:
            self.d.move_to_end(k)
            return True
        if len(self.d) >= self.cap:
            self.d.popitem(last=False)
        self.d[k] = None
        return False


class LFUCache:
    def __init__(self, cap: int):
        self.cap = cap
        self.freq: Dict[int, int] = {}
        self.buckets: Dict[int, OrderedDict[int, None]] = defaultdict(OrderedDict)
        self.min_f = 0

    def access(self, k: int) -> bool:
        if k in self.freq:
            f = self.freq[k]
            del self.buckets[f][k]
            if not self.buckets[f] and self.min_f == f:
                self.min_f += 1
            self.freq[k] = f + 1
            self.buckets[f + 1][k] = None
            return True
        if len(self.freq) >= self.cap:
            evict_k, _ = self.buckets[self.min_f].popitem(last=False)
            del self.freq[evict_k]
        self.freq[k] = 1
        self.buckets[1][k] = None
        self.min_f = 1
        return False


class TwoQCache:
    """Simplified Johnson & Shasha (1994) 2Q: probation FIFO (25%) + protected LRU (75%) + ghost queue."""
    def __init__(self, cap: int):
        self.cap = cap
        self.in_cap = max(1, cap // 4)
        self.main_cap = max(1, cap - self.in_cap)
        self.ghost_cap = cap
        self.q_in: OrderedDict[int, None] = OrderedDict()
        self.q_main: OrderedDict[int, None] = OrderedDict()
        self.q_ghost: OrderedDict[int, None] = OrderedDict()

    def access(self, k: int) -> bool:
        if k in self.q_main:
            self.q_main.move_to_end(k)
            return True
        if k in self.q_in:
            return True
        # Miss
        if k in self.q_ghost:
            del self.q_ghost[k]
            if len(self.q_main) >= self.main_cap:
                self.q_main.popitem(last=False)
            self.q_main[k] = None
        else:
            if len(self.q_in) >= self.in_cap:
                ev, _ = self.q_in.popitem(last=False)
                if len(self.q_ghost) >= self.ghost_cap:
                    self.q_ghost.popitem(last=False)
                self.q_ghost[ev] = None
            self.q_in[k] = None
        return False


def gen_workload(kind: str, n_ops: int, seed: int) -> List[int]:
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, 1001, dtype=np.float64)
    probs = (1.0 / (ranks ** 1.05))
    probs /= probs.sum()
    if kind == "zipf_clean":
        return rng.choice(1000, size=n_ops, p=probs).tolist()
    if kind == "scan_polluted":
        trace: List[int] = []
        scan_id = 10000
        while len(trace) < n_ops:
            trace.extend(rng.choice(1000, size=350, p=probs).tolist())
            # Sequential one-hit-wonder scan burst of 180 keys
            trace.extend(range(scan_id, scan_id + 180))
            scan_id += 180
        return trace[:n_ops]
    if kind == "shifting_hotspot":
        # Phase 1: keys 0..999; Phase 2: shifted to 2000..2999
        p1 = rng.choice(1000, size=n_ops // 2, p=probs).tolist()
        p2 = (rng.choice(1000, size=n_ops - n_ops // 2, p=probs) + 2000).tolist()
        return p1 + p2
    raise ValueError(kind)


def eval_policy(cls, trace: List[int], cap: int) -> float:
    c = cls(cap)
    hits = sum(1 for k in trace if c.access(k))
    return hits / len(trace)


def run_benchmark(out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    policies = {"FIFO": FIFOCache, "LRU": LRUCache, "LFU": LFUCache, "2Q": TwoQCache}
    workloads = ["zipf_clean", "scan_polluted", "shifting_hotspot"]
    caps = [64, 128, 256]
    seeds = [1, 2, 3, 4, 5]
    n_ops = 8000

    summary: Dict = {"n_ops": n_ops, "seeds": len(seeds), "results": {}}
    for wl in workloads:
        summary["results"][wl] = {}
        traces = [gen_workload(wl, n_ops, s) for s in seeds]
        for cap in caps:
            summary["results"][wl][str(cap)] = {}
            for pname, pcls in policies.items():
                hrs = np.array([eval_policy(pcls, tr, cap) * 100.0 for tr in traces])
                summary["results"][wl][str(cap)][pname] = {
                    "mean_hit_pct": round(float(hrs.mean()), 2),
                    "std_hit_pct": round(float(hrs.std(ddof=1)), 2),
                }

    scan128 = summary["results"]["scan_polluted"]["128"]
    shift128 = summary["results"]["shifting_hotspot"]["128"]
    twoq_gain = round(scan128["2Q"]["mean_hit_pct"] - scan128["LRU"]["mean_hit_pct"], 2)
    lfu_gain = round(scan128["LFU"]["mean_hit_pct"] - scan128["LRU"]["mean_hit_pct"], 2)
    summary["hypothesis_check"] = {
        "scan128_lru_pct": scan128["LRU"]["mean_hit_pct"],
        "scan128_2q_pct": scan128["2Q"]["mean_hit_pct"],
        "scan128_lfu_pct": scan128["LFU"]["mean_hit_pct"],
        "twoq_vs_lru_scan_gain_pp": twoq_gain,
        "lfu_vs_lru_scan_gain_pp": lfu_gain,
        "scan_resistant_gain_ge_8pp": bool(twoq_gain >= 8.0 and lfu_gain >= 8.0),
        "shift128_lru_pct": shift128["LRU"]["mean_hit_pct"],
        "shift128_lfu_pct": shift128["LFU"]["mean_hit_pct"],
        "lru_beats_lfu_on_shift": bool(shift128["LRU"]["mean_hit_pct"] > shift128["LFU"]["mean_hit_pct"]),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6), dpi=150)
    colors = {"FIFO": "#64748b", "LRU": "#dc2626", "LFU": "#d97706", "2Q": "#059669"}
    titles = {"zipf_clean": "Clean Zipf (α=1.05)", "scan_polluted": "Scan-Polluted Zipf", "shifting_hotspot": "Shifting Hotspot"}
    for ax, wl in zip(axes, workloads):
        for pname in policies:
            ys = [summary["results"][wl][str(c)][pname]["mean_hit_pct"] for c in caps]
            es = [summary["results"][wl][str(c)][pname]["std_hit_pct"] for c in caps]
            ax.errorbar(caps, ys, yerr=es, marker="o", capsize=3, linewidth=2, label=pname, color=colors[pname])
        ax.set_title(titles[wl], fontsize=11, fontweight="bold")
        ax.set_xticks(caps)
        ax.set_xlabel("Cache Capacity")
        ax.set_ylabel("Hit Rate (%)")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8.5)
    fig.suptitle("Cache Eviction Policies Across Workload Regimes (5 Seeds)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "cache_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    res = run_benchmark(Path(__file__).parent / "results")
    print(json.dumps(res["hypothesis_check"], indent=2))
