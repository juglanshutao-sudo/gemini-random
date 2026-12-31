#!/usr/bin/env python3
"""P15 Exploratory R&D: Hopscotch Hashing vs Linear Probing, Quadratic Probing & Cuckoo Hashing.

Falsifiable Hypothesis:
  At high load factor (Regime 2: alpha=0.85, mixed hits/misses), Hopscotch Hashing (H=32)
  achieves statistically significantly fewer average lookup probes (paired t-test df=11,
  |t| > 2.201) than Linear Probing and Quadratic Probing while maintaining bounded O(H)
  worst-case probes and higher usable load capacity than 2-choice Cuckoo Hashing
  (Regime 3: alpha=0.90 where 2-choice Cuckoo fails to insert without rehashing).
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
T_CRIT = 2.201


def _h(key: int, seed: int, mask: int) -> int:
    z = ((key ^ (seed * 0x9E3779B9)) * 0x45D9F3B) & 0xFFFFFFFF
    z = ((z >> 16) ^ z) & 0xFFFFFFFF
    return z & mask


class LinearProbeTable:
    def __init__(self, cap: int, seed: int) -> None:
        self.cap = cap
        self.mask = cap - 1
        self.seed = seed
        self.slots: List[Optional[int]] = [None] * cap

    def insert(self, key: int) -> bool:
        idx = _h(key, self.seed, self.mask)
        for step in range(self.cap):
            pos = (idx + step) & self.mask
            if self.slots[pos] is None or self.slots[pos] == key:
                self.slots[pos] = key
                return True
        return False

    def lookup_probes(self, key: int) -> Tuple[bool, int]:
        idx = _h(key, self.seed, self.mask)
        for step in range(self.cap):
            pos = (idx + step) & self.mask
            v = self.slots[pos]
            if v is None:
                return False, step + 1
            if v == key:
                return True, step + 1
        return False, self.cap


class QuadraticProbeTable:
    """Power-of-2 triangular quadratic probing: (h + i*(i+1)/2) mod cap visits all slots."""
    def __init__(self, cap: int, seed: int) -> None:
        self.cap = cap
        self.mask = cap - 1
        self.seed = seed
        self.slots: List[Optional[int]] = [None] * cap

    def insert(self, key: int) -> bool:
        idx = _h(key, self.seed, self.mask)
        for i in range(self.cap):
            pos = (idx + (i * (i + 1) // 2)) & self.mask
            if self.slots[pos] is None or self.slots[pos] == key:
                self.slots[pos] = key
                return True
        return False

    def lookup_probes(self, key: int) -> Tuple[bool, int]:
        idx = _h(key, self.seed, self.mask)
        for i in range(self.cap):
            pos = (idx + (i * (i + 1) // 2)) & self.mask
            v = self.slots[pos]
            if v is None:
                return False, i + 1
            if v == key:
                return True, i + 1
        return False, self.cap


class HopscotchTable:
    """Herlihy-Shavit-Tzafrir (2008) Hopscotch Hashing with neighborhood H=32 and hop bitmaps."""
    def __init__(self, cap: int, seed: int, H: int = 32) -> None:
        self.cap = cap
        self.mask = cap - 1
        self.seed = seed
        self.H = H
        self.slots: List[Optional[int]] = [None] * cap
        self.hop_info: List[int] = [0] * cap

    def insert(self, key: int) -> bool:
        home = _h(key, self.seed, self.mask)
        # Check if already present in neighborhood
        bm = self.hop_info[home]
        while bm:
            lsb = bm & -bm
            off = lsb.bit_length() - 1
            if self.slots[(home + off) & self.mask] == key:
                return True
            bm ^= lsb
        # Find nearest empty slot linearly
        dist = -1
        for d in range(self.cap):
            if self.slots[(home + d) & self.mask] is None:
                dist = d
                break
        if dist == -1:
            return False
        # Pull empty slot back within [0, H-1] of home
        while dist >= self.H:
            moved = False
            free_pos = (home + dist) & self.mask
            for back in range(self.H - 1, 0, -1):
                cand_home = (free_pos - back) & self.mask
                cbm = self.hop_info[cand_home]
                if cbm == 0:
                    continue
                # Find earliest offset < back belonging to cand_home
                off = (cbm & -cbm).bit_length() - 1
                if off < back:
                    src_pos = (cand_home + off) & self.mask
                    self.slots[free_pos] = self.slots[src_pos]
                    self.slots[src_pos] = None
                    self.hop_info[cand_home] ^= (1 << off)
                    self.hop_info[cand_home] |= (1 << back)
                    dist -= (back - off)
                    moved = True
                    break
            if not moved:
                return False
        target = (home + dist) & self.mask
        self.slots[target] = key
        self.hop_info[home] |= (1 << dist)
        return True

    def lookup_probes(self, key: int) -> Tuple[bool, int]:
        home = _h(key, self.seed, self.mask)
        bm = self.hop_info[home]
        # Charge 1 probe for reading home bucket (hop_info[home] + slots[home] co-located),
        # plus 1 probe for each additional offset > 0 examined.
        if bm == 0:
            return False, 1
        probes = 1
        while bm:
            lsb = bm & -bm
            off = lsb.bit_length() - 1
            if off > 0:
                probes += 1
            if self.slots[(home + off) & self.mask] == key:
                return True, probes
            bm ^= lsb
        return False, probes


class Cuckoo2Table:
    """2-choice Cuckoo Hashing (two independent hash positions per key)."""
    def __init__(self, cap: int, seed: int) -> None:
        self.cap = cap
        self.mask = cap - 1
        self.seed = seed
        self.slots: List[Optional[int]] = [None] * cap

    def _h1_h2(self, key: int) -> Tuple[int, int]:
        p1 = _h(key, self.seed, self.mask)
        p2 = _h(key, self.seed + 7919, self.mask)
        if p2 == p1:
            p2 = (p1 + 1) & self.mask
        return p1, p2

    def insert(self, key: int) -> bool:
        p1, p2 = self._h1_h2(key)
        if self.slots[p1] == key or self.slots[p2] == key:
            return True
        if self.slots[p1] is None:
            self.slots[p1] = key
            return True
        if self.slots[p2] is None:
            self.slots[p2] = key
            return True
        cur = key
        pos = p1
        for _ in range(256):
            cur, self.slots[pos] = self.slots[pos], cur
            c1, c2 = self._h1_h2(cur)
            pos = c2 if pos == c1 else c1
            if self.slots[pos] is None:
                self.slots[pos] = cur
                return True
        return False

    def lookup_probes(self, key: int) -> Tuple[bool, int]:
        p1, p2 = self._h1_h2(key)
        if self.slots[p1] == key:
            return True, 1
        if self.slots[p2] == key:
            return True, 2
        return False, 2


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    md = sum(diffs) / len(diffs)
    vd = sum((d - md) ** 2 for d in diffs) / (len(diffs) - 1)
    se = math.sqrt(vd / len(diffs)) if vd > 0 else 1e-12
    return md, md / se


def eval_load(cap: int, load: float, include_cuckoo: bool) -> Dict:
    n_keys = int(round(cap * load))
    probes: Dict[str, List[float]] = {"Hopscotch-32": [], "Linear": [], "Quadratic": []}
    if include_cuckoo:
        probes["Cuckoo-2"] = []
    insert_success: Dict[str, List[float]] = {"Hopscotch-32": [], "Linear": [], "Quadratic": [], "Cuckoo-2": []}

    for seed in SEEDS:
        rng = random.Random(seed * 41 + n_keys)
        keys = rng.sample(range(1, 5_000_000), n_keys)
        kset = set(keys)
        misses = []
        while len(misses) < 500:
            c = rng.randrange(1, 5_000_000)
            if c not in kset:
                misses.append(c)
        queries = keys[:500] + misses

        tables = {
            "Hopscotch-32": HopscotchTable(cap, seed, H=32),
            "Linear": LinearProbeTable(cap, seed),
            "Quadratic": QuadraticProbeTable(cap, seed),
            "Cuckoo-2": Cuckoo2Table(cap, seed),
        }
        for name, tbl in tables.items():
            ok_cnt = 0
            for k in keys:
                if tbl.insert(k):
                    ok_cnt += 1
            insert_success[name].append(ok_cnt / n_keys * 100.0)
            if name in probes:
                assert ok_cnt == n_keys, f"{name} failed insert at load={load} seed={seed}"
                tot_p = 0
                for q in queries:
                    found, p = tbl.lookup_probes(q)
                    assert found == (q in kset), f"{name} lookup mismatch"
                    tot_p += p
                probes[name].append(tot_p / len(queries))

    summary = {k: {"mean": round(float(np.mean(v)), 4), "std": round(float(np.std(v, ddof=1)), 4)} for k, v in probes.items()}
    ins_sum = {k: {"mean": round(float(np.mean(v)), 2), "std": round(float(np.std(v, ddof=1)), 2)} for k, v in insert_success.items()}
    tests = {}
    for base in [k for k in probes if k != "Hopscotch-32"]:
        md, tval = paired_t(probes["Hopscotch-32"], probes[base])
        tests[f"Hopscotch_vs_{base}"] = {
            "mean_diff": round(md, 4),
            "t_stat": round(tval, 3),
            "sig_005": abs(tval) > T_CRIT,
        }
    return {"probes_summary": summary, "insert_success_pct": ins_sum, "paired_t_df11": tests, "hopscotch_metadata_bits_per_slot": 32}


def main() -> None:
    CAP = 2048
    results = {
        "regime1_low_load_045": eval_load(CAP, 0.45, include_cuckoo=True),
        "regime2_high_load_085": eval_load(CAP, 0.85, include_cuckoo=False),
        "regime3_extreme_load_090": eval_load(CAP, 0.90, include_cuckoo=False),
    }

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.5), dpi=160)
    pal = {"Hopscotch-32": "#1f77b4", "Linear": "#ff7f0e", "Quadratic": "#2ca02c", "Cuckoo-2": "#9467bd"}

    # Panel 1: Low load 0.45 probes
    # Panel 2: High load 0.85 probes
    # Panel 3: Extreme load 0.90 insert success % (showing Cuckoo-2 breakdown vs Hopscotch-32)
    for idx, (reg, title) in enumerate([
        ("regime1_low_load_045", "Regime 1: Low Load (a=0.45) Avg Probes"),
        ("regime2_high_load_085", "Regime 2: High Load (a=0.85) Avg Probes"),
    ]):
        ax = axes[idx]
        s = results[reg]["probes_summary"]
        names = list(s.keys())
        means = [s[n]["mean"] for n in names]
        stds = [s[n]["std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=[pal[n] for n in names], edgecolor="#222", linewidth=0.7)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.24)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=8.8)
        ax.set_title(title, fontsize=10.2, fontweight="bold")
        ax.set_ylabel("Avg Probes / Lookup (Lower = Better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + sd + ymax * 0.025, f"{m:.2f}",
                    ha="center", va="bottom", fontsize=8.4, fontweight="bold")

    ax = axes[2]
    s3 = results["regime3_extreme_load_090"]["insert_success_pct"]
    names3 = ["Hopscotch-32", "Linear", "Quadratic", "Cuckoo-2"]
    means3 = [s3[n]["mean"] for n in names3]
    stds3 = [s3[n]["std"] for n in names3]
    x = np.arange(len(names3))
    bars = ax.bar(x, means3, yerr=stds3, capsize=4, color=[pal[n] for n in names3], edgecolor="#222", linewidth=0.7)
    ax.set_ylim(0, 118)
    ax.set_xticks(x)
    ax.set_xticklabels(names3, fontsize=8.8)
    ax.set_title("Regime 3: Extreme Load (a=0.90) Insert %", fontsize=10.2, fontweight="bold")
    ax.set_ylabel("Insert Completion Rate (%)", fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    for b, m, sd in zip(bars, means3, stds3):
        ax.text(b.get_x() + b.get_width() / 2, m + sd + 2.5, f"{m:.1f}%",
                ha="center", va="bottom", fontsize=8.4, fontweight="bold")

    fig.suptitle("P15: Hopscotch-32 vs Linear, Quadratic & Cuckoo-2 Hashing (12 Seeds, Cap=2048)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
