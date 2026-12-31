#!/usr/bin/env python3
"""P12 Exploratory R&D: XOR Filter (Graf & Lemire 2020) vs Bloom Filter, Cuckoo Filter & Hash Set.

Falsifiable Hypothesis:
  On static membership sets under a tight bit budget (~10 bits/key), an 8-bit XOR Filter
  (1.23x slot overhead -> ~9.84 bits/key) achieves both a statistically significantly lower
  false-positive rate (paired t-test df=11, |t| > 2.201) than a 10-bit/key Bloom Filter and
  higher space efficiency than a Python Hash Set, while under dynamic insert/delete churn
  (Regime 3), XOR Filter requires full rebuilds so Cuckoo/Bloom/HashSet dominate dynamic update cost.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
T_CRIT = 2.201


def _mix64(x: int, seed: int) -> int:
    z = (x ^ (seed * 0x9E3779B97F4A7C15)) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF


# --- 1. 8-bit XOR Filter (Graf & Lemire 2020, 3-partition peeling) ---
class XorFilter8:
    def __init__(self, keys: List[int], seed: int = 0) -> None:
        keys = list(dict.fromkeys(keys))
        n = len(keys)
        self.block_len = max(4, int(math.ceil(1.23 * n / 3.0)) + 2)
        self.size = self.block_len * 3
        self.fp = bytearray(self.size)
        self.seed = seed
        self._build(keys)

    def _hashes(self, k: int) -> Tuple[int, int, int, int]:
        h = _mix64(k, self.seed)
        h0 = h % self.block_len
        h1 = self.block_len + ((h >> 21) % self.block_len)
        h2 = 2 * self.block_len + ((h >> 42) % self.block_len)
        f = ((h >> 56) ^ (h & 0xFF)) & 0xFF
        return h0, h1, h2, f

    def _build(self, keys: List[int]) -> None:
        for attempt in range(32):
            self.seed += attempt * 17 + 1
            counts = [0] * self.size
            xors = [0] * self.size
            for k in keys:
                h0, h1, h2, _ = self._hashes(k)
                counts[h0] += 1; xors[h0] ^= k
                counts[h1] += 1; xors[h1] ^= k
                counts[h2] += 1; xors[h2] ^= k
            queue = [i for i, c in enumerate(counts) if c == 1]
            stack: List[Tuple[int, int]] = []
            q_idx = 0
            while q_idx < len(queue):
                idx = queue[q_idx]
                q_idx += 1
                if counts[idx] != 1:
                    continue
                k = xors[idx]
                stack.append((k, idx))
                for h in self._hashes(k)[:3]:
                    counts[h] -= 1
                    xors[h] ^= k
                    if counts[h] == 1:
                        queue.append(h)
            if len(stack) == len(keys):
                self.fp = bytearray(self.size)
                for k, idx in reversed(stack):
                    h0, h1, h2, f = self._hashes(k)
                    self.fp[idx] = f ^ self.fp[h0] ^ self.fp[h1] ^ self.fp[h2]
                return
        raise RuntimeError("XOR Filter peeling failed after 32 attempts")

    def contains(self, k: int) -> bool:
        h0, h1, h2, f = self._hashes(k)
        return (self.fp[h0] ^ self.fp[h1] ^ self.fp[h2]) == f

    def bits_per_key(self, n: int) -> float:
        return (self.size * 8.0) / n


# --- 2. Standard Bloom Filter ---
class BloomFilter:
    def __init__(self, n: int, bits_per_key: float, seed: int) -> None:
        self.m = max(64, int(round(n * bits_per_key)))
        self.k = max(1, int(round(bits_per_key * math.log(2))))
        self.seed = seed
        self.bits = bytearray((self.m + 7) // 8)

    def _positions(self, key: int) -> List[int]:
        h1 = _mix64(key, self.seed)
        h2 = _mix64(key, self.seed ^ 0x55AA55AA) | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, key: int) -> None:
        for p in self._positions(key):
            self.bits[p >> 3] |= (1 << (p & 7))

    def contains(self, key: int) -> bool:
        return all((self.bits[p >> 3] >> (p & 7)) & 1 for p in self._positions(key))

    def bits_per_key(self, n: int) -> float:
        return self.m / n


# --- 3. 8-bit Cuckoo Filter (4 slots/bucket, 8-bit fingerprints) ---
class CuckooFilter8:
    def __init__(self, n: int, seed: int, load_factor: float = 0.80) -> None:
        num_buckets = 1
        target = max(16, int(math.ceil(n / (4.0 * load_factor))))
        while num_buckets < target:
            num_buckets <<= 1
        self.num_buckets = num_buckets
        self.mask = num_buckets - 1
        self.seed = seed
        self.buckets: List[List[int]] = [[] for _ in range(num_buckets)]
        self.rng = random.Random(seed)
        self.overflow = 0

    def _fp_i1_i2(self, key: int) -> Tuple[int, int, int]:
        h = _mix64(key, self.seed)
        fp = (h & 0xFF) or 1  # non-zero 8-bit fingerprint
        i1 = (h >> 8) & self.mask
        i2 = (i1 ^ (_mix64(fp, self.seed + 7))) & self.mask
        return fp, i1, i2

    def add(self, key: int) -> bool:
        fp, i1, i2 = self._fp_i1_i2(key)
        if len(self.buckets[i1]) < 4:
            self.buckets[i1].append(fp)
            return True
        if len(self.buckets[i2]) < 4:
            self.buckets[i2].append(fp)
            return True
        idx = i1 if self.rng.getrandbits(1) else i2
        cur_fp = fp
        for _ in range(300):
            slot = self.rng.randrange(4)
            cur_fp, self.buckets[idx][slot] = self.buckets[idx][slot], cur_fp
            idx = (idx ^ (_mix64(cur_fp, self.seed + 7))) & self.mask
            if len(self.buckets[idx]) < 4:
                self.buckets[idx].append(cur_fp)
                return True
        self.overflow += 1
        return False

    def delete(self, key: int) -> bool:
        fp, i1, i2 = self._fp_i1_i2(key)
        if fp in self.buckets[i1]:
            self.buckets[i1].remove(fp)
            return True
        if fp in self.buckets[i2]:
            self.buckets[i2].remove(fp)
            return True
        return False

    def contains(self, key: int) -> bool:
        fp, i1, i2 = self._fp_i1_i2(key)
        return (fp in self.buckets[i1]) or (fp in self.buckets[i2])

    def bits_per_key(self, n: int) -> float:
        return (self.num_buckets * 4 * 8.0) / n


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    md = sum(diffs) / len(diffs)
    vd = sum((d - md) ** 2 for d in diffs) / (len(diffs) - 1)
    se = math.sqrt(vd / len(diffs)) if vd > 0 else 1e-12
    return md, md / se


def main() -> None:
    N = 2000
    Q_NEG = 4000

    # Regime 1: Static membership FPR at ~10 bits/key
    fpr_static: Dict[str, List[float]] = {"XOR-8": [], "Bloom-10b": [], "Cuckoo-8": [], "HashSet": []}
    bpk_static: Dict[str, List[float]] = {"XOR-8": [], "Bloom-10b": [], "Cuckoo-8": [], "HashSet": []}

    # Regime 2: Static membership FPR at ~12 bits/key (Bloom gets 12 bits/key, XOR stays 8-bit ~9.84b)
    fpr_loose: Dict[str, List[float]] = {"XOR-8": [], "Bloom-12b": [], "Cuckoo-8": [], "HashSet": []}

    # Regime 3: Dynamic churn (10 rounds of 25 deletes + 25 inserts) total wall-clock update time (ms)
    dyn_ms: Dict[str, List[float]] = {"XOR-8 (Rebuild)": [], "Bloom-10b (Rebuild on Del)": [], "Cuckoo-8 (In-Place)": [], "HashSet (In-Place)": []}

    for seed in SEEDS:
        rng = random.Random(seed)
        keys = rng.sample(range(1, 10_000_000), N)
        key_set = set(keys)
        neg_keys = []
        while len(neg_keys) < Q_NEG:
            cand = rng.randrange(1, 10_000_000)
            if cand not in key_set:
                neg_keys.append(cand)

        # Regime 1
        xf = XorFilter8(keys, seed=seed)
        bf10 = BloomFilter(N, 10.0, seed=seed)
        cf = CuckooFilter8(N, seed=seed, load_factor=0.80)
        for k in keys:
            bf10.add(k)
            ok = cf.add(k)
            assert ok, f"Cuckoo overflow at seed={seed}"
        # Zero false negatives check
        for k in keys:
            assert xf.contains(k) and bf10.contains(k) and cf.contains(k) and (k in key_set)

        fpr_static["XOR-8"].append(sum(xf.contains(q) for q in neg_keys) / Q_NEG * 100.0)
        fpr_static["Bloom-10b"].append(sum(bf10.contains(q) for q in neg_keys) / Q_NEG * 100.0)
        fpr_static["Cuckoo-8"].append(sum(cf.contains(q) for q in neg_keys) / Q_NEG * 100.0)
        fpr_static["HashSet"].append(0.0)

        bpk_static["XOR-8"].append(xf.bits_per_key(N))
        bpk_static["Bloom-10b"].append(bf10.bits_per_key(N))
        bpk_static["Cuckoo-8"].append(cf.bits_per_key(N))
        bpk_static["HashSet"].append((sys.getsizeof(key_set) * 8.0) / N)

        # Regime 2: Bloom with 12 bits/key
        bf12 = BloomFilter(N, 12.0, seed=seed)
        for k in keys:
            bf12.add(k)
        fpr_loose["XOR-8"].append(fpr_static["XOR-8"][-1])
        fpr_loose["Bloom-12b"].append(sum(bf12.contains(q) for q in neg_keys) / Q_NEG * 100.0)
        fpr_loose["Cuckoo-8"].append(fpr_static["Cuckoo-8"][-1])
        fpr_loose["HashSet"].append(0.0)

        # Regime 3: Dynamic churn (10 rounds of 25 deletes + 25 inserts)
        cur_keys = list(keys)
        fresh_pool = rng.sample(range(20_000_000, 30_000_000), 250)
        # XOR rebuild cost
        t0 = time.perf_counter()
        k_xor = list(cur_keys)
        for r in range(10):
            del k_xor[:25]
            k_xor.extend(fresh_pool[r * 25:(r + 1) * 25])
            _ = XorFilter8(k_xor, seed=seed + r)
        dyn_ms["XOR-8 (Rebuild)"].append((time.perf_counter() - t0) * 1000.0)

        # Bloom rebuild-on-delete cost
        t0 = time.perf_counter()
        k_bf = list(cur_keys)
        for r in range(10):
            del k_bf[:25]
            k_bf.extend(fresh_pool[r * 25:(r + 1) * 25])
            b_tmp = BloomFilter(N, 10.0, seed=seed + r)
            for x in k_bf:
                b_tmp.add(x)
        dyn_ms["Bloom-10b (Rebuild on Del)"].append((time.perf_counter() - t0) * 1000.0)

        # Cuckoo in-place delete + insert
        cf_dyn = CuckooFilter8(N, seed=seed, load_factor=0.75)
        for x in cur_keys:
            cf_dyn.add(x)
        t0 = time.perf_counter()
        k_cf = list(cur_keys)
        for r in range(10):
            for x in k_cf[:25]:
                cf_dyn.delete(x)
            del k_cf[:25]
            new_batch = fresh_pool[r * 25:(r + 1) * 25]
            for x in new_batch:
                assert cf_dyn.add(x), f'Cuckoo churn overflow seed={seed} r={r}'
            k_cf.extend(new_batch)
        dyn_ms["Cuckoo-8 (In-Place)"].append((time.perf_counter() - t0) * 1000.0)

        # HashSet in-place
        hs_dyn = set(cur_keys)
        t0 = time.perf_counter()
        k_hs = list(cur_keys)
        for r in range(10):
            for x in k_hs[:25]:
                hs_dyn.discard(x)
            del k_hs[:25]
            new_batch = fresh_pool[r * 25:(r + 1) * 25]
            hs_dyn.update(new_batch)
            k_hs.extend(new_batch)
        dyn_ms["HashSet (In-Place)"].append((time.perf_counter() - t0) * 1000.0)

    def summarize(d: Dict[str, List[float]]) -> Dict[str, Dict[str, float]]:
        return {k: {"mean": round(float(np.mean(v)), 4), "std": round(float(np.std(v, ddof=1)), 4)} for k, v in d.items()}

    def pt_entry(a: List[float], b: List[float]) -> Dict[str, object]:
        md, ts = paired_t(a, b)
        return {"mean_diff": round(md, 4), "t_stat": round(ts, 4), "sig_005": abs(ts) > T_CRIT}

    results = {
        "regime1_static_tight_10b_fpr_pct": {
            "summary": summarize(fpr_static),
            "bits_per_key": summarize(bpk_static),
            "paired_t_df11": {
                "XOR8_vs_Bloom10b": pt_entry(fpr_static["XOR-8"], fpr_static["Bloom-10b"]),
                "XOR8_vs_Cuckoo8": pt_entry(fpr_static["XOR-8"], fpr_static["Cuckoo-8"]),
            },
        },
        "regime2_static_12b_bloom_fpr_pct": {
            "summary": summarize(fpr_loose),
            "paired_t_df11": {
                "XOR8_vs_Bloom12b": pt_entry(fpr_loose["XOR-8"], fpr_loose["Bloom-12b"]),
            },
        },
        "regime3_dynamic_churn_update_ms": {
            "summary": summarize(dyn_ms),
            "paired_t_df11": {
                "XOR8_vs_Bloom10b": pt_entry(dyn_ms["XOR-8 (Rebuild)"], dyn_ms["Bloom-10b (Rebuild on Del)"]),
                "XOR8_vs_Cuckoo8": pt_entry(dyn_ms["XOR-8 (Rebuild)"], dyn_ms["Cuckoo-8 (In-Place)"]),
                "XOR8_vs_HashSet": pt_entry(dyn_ms["XOR-8 (Rebuild)"], dyn_ms["HashSet (In-Place)"]),
            },
        },
    }

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Plot 3 panels
    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.5), dpi=160)
    pal = ["#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd"]

    panels = [
        (axes[0], fpr_static, "Regime 1: Tight ~10b/key FPR (%)", "False Positive Rate (%)"),
        (axes[1], fpr_loose, "Regime 2: Bloom-12b vs XOR-8 FPR (%)", "False Positive Rate (%)"),
        (axes[2], dyn_ms, "Regime 3: Dynamic Churn (10x50 ops)", "Total Update Time (ms)"),
    ]
    for ax, data_map, title, ylabel in panels:
        labels = [k.replace(" (", "\n(") for k in data_map.keys()]
        means = [float(np.mean(v)) for v in data_map.values()]
        stds = [float(np.std(v, ddof=1)) for v in data_map.values()]
        x = np.arange(len(labels))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=pal, edgecolor="#222", linewidth=0.7)
        ymax = max(m + s for m, s in zip(means, stds)) or 1.0
        ax.set_ylim(0, ymax * 1.24)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=8.3)
        ax.set_title(title, fontsize=10.2, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.025, f"{m:.2f}",
                    ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    fig.suptitle("P12: XOR-8 Filter vs Bloom, Cuckoo-8 & Hash Set (12 Seeds, N=2000)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
