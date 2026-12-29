#!/usr/bin/env python3
"""
Bloom Filter vs. Counting Bloom vs. Cuckoo Filter Lab (Batch 3 P12 - Exploratory R&D)
From-scratch probabilistic membership filters comparing bits-per-element, empirical FPR,
lookup throughput, and deletion fidelity across target FPR regimes.
"""
import argparse
import hashlib
import json
import math
import time
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _h64(key: str, salt: int) -> int:
    return int(hashlib.blake2b(f"{salt}:{key}".encode("utf-8"), digest_size=8).hexdigest(), 16)


class BloomFilter:
    def __init__(self, n: int, target_fpr: float):
        self.m = max(64, int(math.ceil(-n * math.log(target_fpr) / (math.log(2) ** 2))))
        self.k = max(1, int(round((self.m / n) * math.log(2))))
        self.bits = bytearray((self.m + 7) // 8)

    def _positions(self, key: str):
        h1 = _h64(key, 1)
        h2 = _h64(key, 2) | 1
        for i in range(self.k):
            yield (h1 + i * h2) % self.m

    def add(self, key: str) -> bool:
        for pos in self._positions(key):
            self.bits[pos >> 3] |= 1 << (pos & 7)
        return True

    def contains(self, key: str) -> bool:
        for pos in self._positions(key):
            if not (self.bits[pos >> 3] & (1 << (pos & 7))):
                return False
        return True

    def total_bits(self) -> int:
        return self.m


class CountingBloomFilter:
    """4-bit counters per slot (4x Bloom memory) enabling deletion."""

    def __init__(self, n: int, target_fpr: float):
        self.m = max(64, int(math.ceil(-n * math.log(target_fpr) / (math.log(2) ** 2))))
        self.k = max(1, int(round((self.m / n) * math.log(2))))
        self.counters = bytearray(self.m)

    def _positions(self, key: str):
        h1 = _h64(key, 1)
        h2 = _h64(key, 2) | 1
        for i in range(self.k):
            yield (h1 + i * h2) % self.m

    def add(self, key: str) -> bool:
        for pos in self._positions(key):
            if self.counters[pos] < 15:
                self.counters[pos] += 1
        return True

    def delete(self, key: str) -> bool:
        if not self.contains(key):
            return False
        for pos in self._positions(key):
            if self.counters[pos] > 0:
                self.counters[pos] -= 1
        return True

    def contains(self, key: str) -> bool:
        return all(self.counters[pos] > 0 for pos in self._positions(key))

    def total_bits(self) -> int:
        return self.m * 4


class CuckooFilter:
    """Fan et al. (2014) Cuckoo Filter with b=4 entries per bucket & partial-key cuckoo kicking."""

    def __init__(self, n: int, target_fpr: float, bucket_size: int = 4, load_factor: float = 0.88):
        self.b = bucket_size
        # f >= ceil(log2(2*b / fpr))
        self.fp_bits = max(8, int(math.ceil(math.log2(2 * self.b / target_fpr))))
        self.fp_mask = (1 << self.fp_bits) - 1
        raw_buckets = max(8, int(math.ceil(n / (self.b * load_factor))))
        # Power-of-two buckets so XOR alt_index stays in range
        self.num_buckets = 1 << (raw_buckets - 1).bit_length()
        self.bucket_mask = self.num_buckets - 1
        self.buckets: List[List[int]] = [[] for _ in range(self.num_buckets)]
        self.max_kicks = 500
        self.rng = np.random.default_rng(17)

    def _fp(self, key: str) -> int:
        fp = _h64(key, 99) & self.fp_mask
        return fp if fp != 0 else 1

    def _i1(self, key: str) -> int:
        return _h64(key, 7) & self.bucket_mask

    def _alt(self, idx: int, fp: int) -> int:
        h_fp = _h64(str(fp), 13) & self.bucket_mask
        return (idx ^ h_fp) & self.bucket_mask

    def add(self, key: str) -> bool:
        fp = self._fp(key)
        i1 = self._i1(key)
        i2 = self._alt(i1, fp)
        if len(self.buckets[i1]) < self.b:
            self.buckets[i1].append(fp)
            return True
        if len(self.buckets[i2]) < self.b:
            self.buckets[i2].append(fp)
            return True
        idx = i1 if self.rng.random() < 0.5 else i2
        cur_fp = fp
        for _ in range(self.max_kicks):
            slot = int(self.rng.integers(0, self.b))
            self.buckets[idx][slot], cur_fp = cur_fp, self.buckets[idx][slot]
            idx = self._alt(idx, cur_fp)
            if len(self.buckets[idx]) < self.b:
                self.buckets[idx].append(cur_fp)
                return True
        return False

    def contains(self, key: str) -> bool:
        fp = self._fp(key)
        i1 = self._i1(key)
        if fp in self.buckets[i1]:
            return True
        i2 = self._alt(i1, fp)
        return fp in self.buckets[i2]

    def delete(self, key: str) -> bool:
        fp = self._fp(key)
        i1 = self._i1(key)
        if fp in self.buckets[i1]:
            self.buckets[i1].remove(fp)
            return True
        i2 = self._alt(i1, fp)
        if fp in self.buckets[i2]:
            self.buckets[i2].remove(fp)
            return True
        return False

    def total_bits(self) -> int:
        return self.num_buckets * self.b * self.fp_bits


def run_benchmark(n_keys: int = 3500, n_probes: int = 10000) -> Dict:
    fprs = [0.02, 0.005, 0.001]
    res = {"config": {"n_keys": n_keys, "n_probes": n_probes, "target_fprs": fprs}, "regimes": {}}
    pos_keys = [f"in:{i}" for i in range(n_keys)]
    neg_keys = [f"out:{i}" for i in range(n_probes)]

    for target in fprs:
        tkey = f"{target:.3f}"
        res["regimes"][tkey] = {}
        for name, cls in [("Bloom", BloomFilter), ("CountingBloom", CountingBloomFilter), ("Cuckoo", CuckooFilter)]:
            filt = cls(n_keys, target)
            t0 = time.perf_counter()
            ok_ins = sum(1 for k in pos_keys if filt.add(k))
            ins_ms = (time.perf_counter() - t0) * 1000.0

            # Verify zero false negatives on inserted keys
            fn = sum(1 for k in pos_keys[:ok_ins] if not filt.contains(k))
            t1 = time.perf_counter()
            fp = sum(1 for k in neg_keys if filt.contains(k))
            q_ms = (time.perf_counter() - t1) * 1000.0

            del_supported = hasattr(filt, "delete")
            del_fn_after = None
            if del_supported:
                for k in pos_keys[:500]:
                    filt.delete(k)
                del_fn_after = sum(1 for k in pos_keys[500:ok_ins] if not filt.contains(k))

            res["regimes"][tkey][name] = {
                "inserted": ok_ins,
                "bits_per_element": round(filt.total_bits() / max(1, ok_ins), 2),
                "empirical_fpr": round(fp / n_probes, 5),
                "false_negatives": fn,
                "insert_ms": round(ins_ms, 2),
                "query_10k_ms": round(q_ms, 2),
                "supports_delete": del_supported,
                "post_delete_false_negatives": del_fn_after,
            }

    # Hypothesis check at low FPR (0.001): Cuckoo beats CountingBloom by >= 2x space and beats Bloom in space OR matches within 15%
    c001 = res["regimes"]["0.001"]["Cuckoo"]
    cb001 = res["regimes"]["0.001"]["CountingBloom"]
    b001 = res["regimes"]["0.001"]["Bloom"]
    res["hypothesis_check"] = {
        "cuckoo_bpe_at_001": c001["bits_per_element"],
        "bloom_bpe_at_001": b001["bits_per_element"],
        "counting_bloom_bpe_at_001": cb001["bits_per_element"],
        "cuckoo_vs_counting_bloom_savings_pct": round((cb001["bits_per_element"] - c001["bits_per_element"]) / cb001["bits_per_element"] * 100.0, 2),
        "cuckoo_zero_fn_after_delete": c001["post_delete_false_negatives"] == 0,
        "all_zero_false_negatives": all(
            res["regimes"][f"{f:.3f}"][n]["false_negatives"] == 0
            for f in fprs for n in ("Bloom", "CountingBloom", "Cuckoo")
        ),
    }
    return res


def plot_benchmark(results: Dict, out_path: Path) -> None:
    fprs = results["config"]["target_fprs"]
    labels = [f"{f*100:.1f}%" for f in fprs]
    names = ["Bloom", "CountingBloom", "Cuckoo"]
    colors = ["#2563eb", "#d97706", "#059669"]

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), dpi=150)
    x = np.arange(len(fprs))
    w = 0.24
    for i, (n, col) in enumerate(zip(names, colors)):
        bpe = [results["regimes"][f"{f:.3f}"][n]["bits_per_element"] for f in fprs]
        axes[0].bar(x + (i - 1) * w, bpe, w, label=n, color=col)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_xlabel("Target False Positive Rate")
    axes[0].set_ylabel("Space Cost (Bits / Element)")
    axes[0].set_title("Memory Efficiency (Lower is Better)", fontsize=11, fontweight="bold")
    axes[0].grid(True, axis="y", alpha=0.25)
    axes[0].legend()

    for n, col in zip(names, colors):
        emp = [results["regimes"][f"{f:.3f}"][n]["empirical_fpr"] * 100.0 for f in fprs]
        axes[1].plot(labels, emp, "o-", label=n, color=col, linewidth=2.2)
    axes[1].plot(labels, [f * 100.0 for f in fprs], "k--", label="Target FPR", linewidth=1.2)
    axes[1].set_xlabel("Target False Positive Rate")
    axes[1].set_ylabel("Empirical FPR (%)")
    axes[1].set_title("Empirical vs. Target False Positive Rate (10k Probes)", fontsize=11, fontweight="bold")
    axes[1].grid(True, alpha=0.25)
    axes[1].legend()

    fig.suptitle("Probabilistic Membership Filters: Bloom vs. Counting Bloom vs. Cuckoo", fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Bloom vs Cuckoo Filter Benchmark")
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_benchmark()
    plot_benchmark(res, out_dir / "filter_benchmark.png")
    (out_dir / "summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
