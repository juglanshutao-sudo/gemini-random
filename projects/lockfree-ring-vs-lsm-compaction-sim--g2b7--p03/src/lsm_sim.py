#!/usr/bin/env python3
"""
P03: LSM-Tree Compaction Policy & Monkey Optimal Bloom-Filter Simulator
Compares Size-Tiered, RocksDB Hybrid (Tiered L0 + Leveled L1+), Pure Leveled, and Lazy Leveling (Dostoevsky).
Gemini Random Batch 20261230-g2b7
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


@dataclass
class Run:
    keys: set[int]
    size_mb: float
    level: int


class LSMCompactionSim:
    """Discrete-event LSM-Tree compaction & I/O cost simulator."""

    def __init__(
        self,
        policy: str,
        size_ratio: int = 4,
        memtable_keys: int = 250,
        l0_trigger: int = 4,
        bloom_bits_per_key: float = 10.0,
        bloom_mode: str = "uniform",  # "uniform" or "monkey"
    ) -> None:
        self.policy = policy  # "tiered", "rocksdb_hybrid", "pure_leveled", "lazy_leveling"
        self.T = size_ratio
        self.memtable_keys = memtable_keys
        self.l0_trigger = l0_trigger
        self.bloom_bits = bloom_bits_per_key
        self.bloom_mode = bloom_mode

        self.memtable: set[int] = set()
        self.levels: List[List[Run]] = [[] for _ in range(7)]  # L0..L6
        self.logical_keys: set[int] = set()

        self.bytes_user_written_mb = 0.0
        self.bytes_disk_written_mb = 0.0
        self.peak_disk_mb = 0.0
        self.compaction_count = 0

    def _mb_for_keys(self, n_keys: int) -> float:
        return n_keys * 0.004  # 4 KB per KV entry for readable MB units

    def _current_disk_mb(self) -> float:
        return sum(r.size_mb for lvl in self.levels for r in lvl)

    def _level_capacity_mb(self, lvl: int) -> float:
        base = self._mb_for_keys(self.memtable_keys) * self.l0_trigger
        return base * (self.T ** max(0, lvl - 1))

    def _record_peak(self, extra_temp_mb: float = 0.0) -> None:
        cur = self._current_disk_mb() + extra_temp_mb
        if cur > self.peak_disk_mb:
            self.peak_disk_mb = cur

    def put(self, key: int) -> None:
        self.memtable.add(key)
        self.logical_keys.add(key)
        self.bytes_user_written_mb += self._mb_for_keys(1)
        if len(self.memtable) >= self.memtable_keys:
            self._flush_memtable()

    def _flush_memtable(self) -> None:
        mb = self._mb_for_keys(len(self.memtable))
        self.bytes_disk_written_mb += mb
        self.levels[0].append(Run(keys=set(self.memtable), size_mb=mb, level=0))
        self.memtable.clear()
        self._record_peak()
        self._maybe_compact()

    def _merge_runs(self, runs: List[Run], target_level: int) -> Run:
        merged_keys: set[int] = set()
        input_mb = 0.0
        for r in runs:
            merged_keys |= r.keys
            input_mb += r.size_mb
        out_mb = self._mb_for_keys(len(merged_keys))
        # During compaction, both input and output coexist temporarily on disk!
        self._record_peak(extra_temp_mb=out_mb)
        self.bytes_disk_written_mb += out_mb
        self.compaction_count += 1
        return Run(keys=merged_keys, size_mb=out_mb, level=target_level)

    def _maybe_compact(self) -> None:
        if self.policy == "tiered":
            for lvl in range(len(self.levels) - 1):
                if len(self.levels[lvl]) >= self.T:
                    merged = self._merge_runs(self.levels[lvl], lvl + 1)
                    self.levels[lvl] = []
                    self.levels[lvl + 1].append(merged)
                    self._record_peak()
        elif self.policy == "rocksdb_hybrid":
            # Tiered L0 (up to l0_trigger runs), Leveled L1+ (1 sorted run per level, rewritten on merge)
            if len(self.levels[0]) >= self.l0_trigger:
                to_merge = self.levels[0] + self.levels[1]
                merged = self._merge_runs(to_merge, 1)
                self.levels[0] = []
                self.levels[1] = [merged]
                self._record_peak()
            for lvl in range(1, len(self.levels) - 1):
                lvl_mb = sum(r.size_mb for r in self.levels[lvl])
                cap = self._level_capacity_mb(lvl)
                if lvl_mb > cap and self.levels[lvl]:
                    # Compact excess fraction into lvl+1 (leveled overlapping rewrite)
                    src = self.levels[lvl][0]
                    excess_keys = list(src.keys)
                    n_move = max(1, len(excess_keys) // 2)
                    move_set = set(excess_keys[:n_move])
                    keep_set = set(excess_keys[n_move:])
                    moved_run = Run(keys=move_set, size_mb=self._mb_for_keys(len(move_set)), level=lvl)
                    to_merge = [moved_run] + self.levels[lvl + 1]
                    merged = self._merge_runs(to_merge, lvl + 1)
                    self.levels[lvl] = [Run(keys=keep_set, size_mb=self._mb_for_keys(len(keep_set)), level=lvl)] if keep_set else []
                    self.levels[lvl + 1] = [merged]
                    self._record_peak()
        elif self.policy == "pure_leveled":
            # Even L0 merges immediately into L1
            if len(self.levels[0]) >= 1:
                to_merge = self.levels[0] + self.levels[1]
                merged = self._merge_runs(to_merge, 1)
                self.levels[0] = []
                self.levels[1] = [merged]
                self._record_peak()
            for lvl in range(1, len(self.levels) - 1):
                lvl_mb = sum(r.size_mb for r in self.levels[lvl])
                if lvl_mb > self._level_capacity_mb(lvl) and self.levels[lvl]:
                    to_merge = self.levels[lvl] + self.levels[lvl + 1]
                    merged = self._merge_runs(to_merge, lvl + 1)
                    self.levels[lvl] = []
                    self.levels[lvl + 1] = [merged]
                    self._record_peak()
        elif self.policy == "lazy_leveling":
            # Dostoevsky: Tiered on all levels except the deepest non-empty level, which is Leveled
            for lvl in range(len(self.levels) - 1):
                deepest = max([i for i, lv in enumerate(self.levels) if lv], default=1)
                deepest = max(deepest, 1)
                if len(self.levels[lvl]) >= self.T:
                    if lvl + 1 >= deepest:
                        to_merge = self.levels[lvl] + self.levels[lvl + 1]
                        merged = self._merge_runs(to_merge, lvl + 1)
                        self.levels[lvl] = []
                        self.levels[lvl + 1] = [merged]
                    else:
                        merged = self._merge_runs(self.levels[lvl], lvl + 1)
                        self.levels[lvl] = []
                        self.levels[lvl + 1].append(merged)
                    self._record_peak()

    def _bloom_fpr_by_level(self) -> Dict[int, float]:
        """Compute per-level Bloom filter FPR under uniform vs Monkey optimal bit allocation."""
        non_empty = [(i, sum(len(r.keys) for r in lvl)) for i, lvl in enumerate(self.levels) if lvl]
        if not non_empty:
            return {}
        ln2_sq = math.log(2.0) ** 2
        if self.bloom_mode == "uniform":
            fpr = math.exp(-self.bloom_bits * ln2_sq)
            return {i: fpr for i, _ in non_empty}

        # Monkey (SIGMOD '17) with exact iterative water-filling to strictly conserve sum(n_i * b_i) == total_bits
        total_keys = sum(n for _, n in non_empty)
        total_bits = self.bloom_bits * total_keys
        step_bits = math.log(self.T) / ln2_sq
        active = list(non_empty)
        alloc: Dict[int, float] = {i: 0.0 for i, _ in non_empty}
        while active:
            max_lvl = max(i for i, _ in active)
            act_keys = sum(n for _, n in active)
            weighted_offsets = sum(n * (max_lvl - i) * step_bits for i, n in active)
            b_deep = (total_bits - weighted_offsets) / max(1, act_keys)
            neg = [item for item in active if b_deep + (max_lvl - item[0]) * step_bits <= 0.0]
            if not neg:
                for i, _ in active:
                    alloc[i] = b_deep + (max_lvl - i) * step_bits
                break
            for item in neg:
                alloc[item[0]] = 0.0
                active.remove(item)
        return {i: min(1.0, math.exp(-alloc[i] * ln2_sq)) for i, _ in non_empty}

    def expected_zero_lookup_io(self) -> float:
        """Expected disk block reads for a non-existent key (exact analytical expectation over current runs)."""
        fprs = self._bloom_fpr_by_level()
        return float(sum(len(self.levels[i]) * fprs.get(i, 1.0) for i in range(len(self.levels)) if self.levels[i]))

    def expected_existing_lookup_io(self, sample_keys: List[int]) -> float:
        """Average disk reads for existing keys: check from L0 downward until found."""
        fprs = self._bloom_fpr_by_level()
        total_io = 0.0
        for k in sample_keys:
            if k in self.memtable:
                continue
            io = 0.0
            found = False
            for i, lvl in enumerate(self.levels):
                if not lvl:
                    continue
                fpr = fprs.get(i, 1.0)
                for r in lvl:
                    if k in r.keys:
                        io += 1.0
                        found = True
                        break
                    else:
                        io += fpr
                if found:
                    break
            total_io += io
        return total_io / max(1, len(sample_keys))

    def metrics(self, sample_existing: List[int]) -> Dict[str, float]:
        logical_mb = max(1e-6, self._mb_for_keys(len(self.logical_keys)))
        steady_mb = self._current_disk_mb()
        waf = self.bytes_disk_written_mb / max(1e-6, self.bytes_user_written_mb)
        steady_saf = steady_mb / logical_mb
        peak_saf = self.peak_disk_mb / logical_mb
        zero_raf = self.expected_zero_lookup_io()
        exist_raf = self.expected_existing_lookup_io(sample_existing)
        return {
            "waf": round(waf, 3),
            "steady_saf": round(steady_saf, 3),
            "peak_temp_saf": round(peak_saf, 3),
            "zero_lookup_raf": round(zero_raf, 4),
            "existing_lookup_raf": round(exist_raf, 4),
            "compactions": self.compaction_count,
        }


def generate_workload(kind: str, n_ops: int, seed: int = 2026) -> List[int]:
    rng = np.random.default_rng(seed)
    if kind == "uniform_write":
        return [int(x) for x in rng.integers(0, n_ops * 2, size=n_ops)]
    elif kind == "zipf_update":
        # Heavy key overwrite skew (Zipf alpha=1.2)
        z = rng.zipf(1.25, size=n_ops)
        return [int(x % 3500) for x in z]
    elif kind == "sequential_append":
        return list(range(n_ops))
    raise ValueError(kind)


def run_benchmark() -> Dict:
    policies = ["tiered", "lazy_leveling", "rocksdb_hybrid", "pure_leveled"]
    workloads = ["uniform_write", "zipf_update"]
    n_ops = 18000
    results: Dict = {"n_ops": n_ops, "size_ratio": 4, "bloom_bits_per_key": 8.0, "workloads": {}}

    for wl in workloads:
        keys = generate_workload(wl, n_ops, seed=20261230)
        sample_existing = keys[-400:]
        results["workloads"][wl] = {}
        for pol in policies:
            results["workloads"][wl][pol] = {}
            for bloom_mode in ["uniform", "monkey"]:
                sim = LSMCompactionSim(
                    policy=pol,
                    size_ratio=4,
                    memtable_keys=250,
                    l0_trigger=4,
                    bloom_bits_per_key=8.0,
                    bloom_mode=bloom_mode,
                )
                for k in keys:
                    sim.put(k)
                if sim.memtable:
                    sim._flush_memtable()
                on_disk_sample = sorted(sim.logical_keys)[:400]
                results["workloads"][wl][pol][bloom_mode] = sim.metrics(on_disk_sample)
    return results


def plot_results(results: Dict, out_png: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    policies = ["tiered", "lazy_leveling", "rocksdb_hybrid", "pure_leveled"]
    labels = ["Size-Tiered", "Lazy Leveling\n(Dostoevsky)", "RocksDB Hybrid\n(L0 Tier+L1+ Lvl)", "Pure Leveled"]
    x = np.arange(len(policies))

    # Panel 1: WAF comparison across workloads
    ax = axes[0]
    w_unif = [results["workloads"]["uniform_write"][p]["uniform"]["waf"] for p in policies]
    w_zipf = [results["workloads"]["zipf_update"][p]["uniform"]["waf"] for p in policies]
    ax.bar(x - 0.18, w_unif, width=0.34, color="#264653", label="Uniform Writes")
    ax.bar(x + 0.18, w_zipf, width=0.34, color="#2a9d8f", label="Zipfian Updates")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Write Amplification Factor (WAF)")
    ax.set_title("A. Write Amplification (Lower = Faster Writes)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel 2: Steady vs Peak Temporary SAF (Zipfian updates)
    ax = axes[1]
    s_steady = [results["workloads"]["zipf_update"][p]["uniform"]["steady_saf"] for p in policies]
    s_peak = [results["workloads"]["zipf_update"][p]["uniform"]["peak_temp_saf"] for p in policies]
    ax.bar(x - 0.18, s_steady, width=0.34, color="#e9c46a", label="Steady-State SAF")
    ax.bar(x + 0.18, s_peak, width=0.34, color="#e76f51", label="Peak Temp Merge SAF")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Space Amplification Factor (SAF)")
    ax.set_title("B. Steady vs. Peak Temporary Disk SAF (Zipf)")
    ax.set_ylim(0, max(s_peak) * 1.28)
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel 3: Zero-Result Point Lookup I/O (Uniform vs Monkey Bloom)
    ax = axes[2]
    r_unif = [results["workloads"]["uniform_write"][p]["uniform"]["zero_lookup_raf"] for p in policies]
    r_monk = [results["workloads"]["uniform_write"][p]["monkey"]["zero_lookup_raf"] for p in policies]
    ax.bar(x - 0.18, r_unif, width=0.34, color="#457b9d", label="Uniform Bloom (8 bpk)")
    ax.bar(x + 0.18, r_monk, width=0.34, color="#1d3557", label="Monkey Optimal Bloom (8 bpk)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Expected Disk Reads / Zero-Result Query")
    ax.set_title("C. Zero-Result Lookup RAF: Uniform vs. Monkey")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    res = run_benchmark()
    ev = root / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_results(res, ev / "p03_lsm_compaction_bench.png")
    print(json.dumps(res["workloads"]["uniform_write"], indent=2))


if __name__ == "__main__":
    main()
