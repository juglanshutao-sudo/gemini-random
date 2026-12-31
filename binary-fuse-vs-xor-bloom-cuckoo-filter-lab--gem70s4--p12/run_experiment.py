#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 70 P12): Binary Fuse vs Xor8 vs Bloom vs Cuckoo Filter (8-bit fingerprint)."""
from __future__ import annotations
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(7012, 7024))  # 12 seeds
N_KEYS = 16000
N_NEG = 10000
T_CRIT_11 = 2.201
MASK64 = (1 << 64) - 1


def mix64(x: int) -> int:
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
    return (x ^ (x >> 31)) & MASK64


def fp8(h: int) -> int:
    return (h ^ (h >> 32)) & 0xFF


class BloomFilter:
    def __init__(self, keys: list[int], target_fpr: float = 1.0 / 256.0):
        n = len(keys)
        self.m = int(math.ceil(-n * math.log(target_fpr) / (math.log(2) ** 2)))
        self.k = max(1, int(round((self.m / n) * math.log(2))))
        self.bits = bytearray((self.m + 7) // 8)
        for key in keys:
            h1 = mix64(key ^ 0x1111)
            h2 = mix64(key ^ 0x2222) | 1
            for i in range(self.k):
                pos = (h1 + i * h2) % self.m
                self.bits[pos >> 3] |= 1 << (pos & 7)

    def contains(self, key: int) -> bool:
        h1 = mix64(key ^ 0x1111)
        h2 = mix64(key ^ 0x2222) | 1
        for i in range(self.k):
            pos = (h1 + i * h2) % self.m
            if not (self.bits[pos >> 3] & (1 << (pos & 7))):
                return False
        return True

    def bits_per_key(self, n: int) -> float:
        return self.m / n


class Xor8Filter:
    """3-wise Xor8 filter (Graf & Lemire 2020), ~1.23*N + 32 bytes."""
    def __init__(self, keys: list[int]):
        keys = list(dict.fromkeys(keys))
        n = len(keys)
        block = max(1, int(math.floor(1.23 * n / 3.0)) + 12)
        self.block = block
        self.size = 3 * block
        for attempt in range(50):
            self.seed = mix64(0x9E3779B97F4A7C15 + attempt)
            xor_mask = [0] * self.size
            cnt = [0] * self.size
            for key in keys:
                h = mix64(key ^ self.seed)
                h0, h1, h2 = self._locs(h)
                xor_mask[h0] ^= h; cnt[h0] += 1
                xor_mask[h1] ^= h; cnt[h1] += 1
                xor_mask[h2] ^= h; cnt[h2] += 1
            q = [i for i in range(self.size) if cnt[i] == 1]
            stack = []
            while q:
                idx = q.pop()
                if cnt[idx] != 1:
                    continue
                h = xor_mask[idx]
                stack.append((h, idx))
                for loc in self._locs(h):
                    xor_mask[loc] ^= h
                    cnt[loc] -= 1
                    if cnt[loc] == 1:
                        q.append(loc)
            if len(stack) == n:
                self.fp = bytearray(self.size)
                for h, idx in reversed(stack):
                    h0, h1, h2 = self._locs(h)
                    self.fp[idx] = fp8(h) ^ self.fp[h0] ^ self.fp[h1] ^ self.fp[h2]
                return
        raise RuntimeError("Xor8 build failed")

    def _locs(self, h: int) -> tuple[int, int, int]:
        b = self.block
        return (h % b, b + ((h >> 21) % b), 2 * b + ((h >> 42) % b))

    def contains(self, key: int) -> bool:
        h = mix64(key ^ self.seed)
        h0, h1, h2 = self._locs(h)
        return (self.fp[h0] ^ self.fp[h1] ^ self.fp[h2]) == fp8(h)

    def bits_per_key(self, n: int) -> float:
        return (self.size * 8.0) / n


class BinaryFuse8Filter:
    """3-wise Binary Fuse Filter (Graf & Lemire 2022), ~1.125*N bytes."""
    def __init__(self, keys: list[int]):
        keys = list(dict.fromkeys(keys))
        n = len(keys)
        # Graf & Lemire (ACM JEA 2022) exact 3-wise Binary Fuse parameterization
        arity_exp = int(math.floor(math.log(max(n, 2)) / math.log(3.33) + 2.25))
        self.seg_len = min(1 << arity_exp, 1 << 18)
        self.seg_len_mask = self.seg_len - 1
        size_factor = max(1.125, 0.875 + 0.25 * max(1.0, math.log(1_000_000) / math.log(max(n, 2))))
        cap = int(math.ceil(n * size_factor))
        seg_count = max(3, (cap + self.seg_len - 1) // self.seg_len)
        self.seg_count = seg_count
        self.seg_count_len = (seg_count - 2) * self.seg_len
        self.size = self.seg_count * self.seg_len
        for attempt in range(80):
            self.seed = mix64(0xD1B54A32D192ED03 + attempt)
            xor_mask = [0] * self.size
            cnt = [0] * self.size
            for key in keys:
                h = mix64(key ^ self.seed)
                h0, h1, h2 = self._locs(h)
                xor_mask[h0] ^= h; cnt[h0] += 1
                xor_mask[h1] ^= h; cnt[h1] += 1
                xor_mask[h2] ^= h; cnt[h2] += 1
            q = [i for i in range(self.size) if cnt[i] == 1]
            stack = []
            while q:
                idx = q.pop()
                if cnt[idx] != 1:
                    continue
                h = xor_mask[idx]
                stack.append((h, idx))
                for loc in self._locs(h):
                    xor_mask[loc] ^= h
                    cnt[loc] -= 1
                    if cnt[loc] == 1:
                        q.append(loc)
            if len(stack) == n:
                self.fp = bytearray(self.size)
                for h, idx in reversed(stack):
                    h0, h1, h2 = self._locs(h)
                    self.fp[idx] = fp8(h) ^ self.fp[h0] ^ self.fp[h1] ^ self.fp[h2]
                return
        raise RuntimeError("BinaryFuse8 build failed")

    def _locs(self, h: int) -> tuple[int, int, int]:
        seg = (h % (self.seg_count - 2))
        base = seg * self.seg_len
        h0 = base + ((h >> 16) & self.seg_len_mask)
        h1 = base + self.seg_len + ((h >> 32) & self.seg_len_mask)
        h2 = base + 2 * self.seg_len + ((h >> 48) & self.seg_len_mask)
        return (h0, h1, h2)

    def contains(self, key: int) -> bool:
        h = mix64(key ^ self.seed)
        h0, h1, h2 = self._locs(h)
        return (self.fp[h0] ^ self.fp[h1] ^ self.fp[h2]) == fp8(h)

    def bits_per_key(self, n: int) -> float:
        return (self.size * 8.0) / n


class CuckooFilter8:
    """4-slot bucket Cuckoo Filter with 8-bit non-zero fingerprint (~1.08*N capacity -> ~8.6-9.2 bits/key, but FPR ~ 8/255)."""
    def __init__(self, keys: list[int], seed: int):
        n = len(keys)
        # Choose power-of-2 bucket count with ~90% load factor (4 slots per bucket)
        nb = 1
        while nb * 4 * 0.90 < n:
            nb <<= 1
        self.nb = nb
        self.mask = nb - 1
        self.buckets: list[list[int]] = [[] for _ in range(nb)]
        rng = random.Random(seed)
        for key in keys:
            h = mix64(key ^ 0x5555)
            f = (fp8(h) or 1)
            i1 = h & self.mask
            i2 = (i1 ^ mix64(f)) & self.mask
            if len(self.buckets[i1]) < 4:
                self.buckets[i1].append(f)
                continue
            if len(self.buckets[i2]) < 4:
                self.buckets[i2].append(f)
                continue
            idx = i1 if rng.random() < 0.5 else i2
            cur_f = f
            placed = False
            for _ in range(500):
                pos = rng.randrange(4)
                cur_f, self.buckets[idx][pos] = self.buckets[idx][pos], cur_f
                idx = (idx ^ mix64(cur_f)) & self.mask
                if len(self.buckets[idx]) < 4:
                    self.buckets[idx].append(cur_f)
                    placed = True
                    break
            if not placed:
                raise RuntimeError("CuckooFilter8 overflow")

    def contains(self, key: int) -> bool:
        h = mix64(key ^ 0x5555)
        f = (fp8(h) or 1)
        i1 = h & self.mask
        if f in self.buckets[i1]:
            return True
        i2 = (i1 ^ mix64(f)) & self.mask
        return f in self.buckets[i2]

    def bits_per_key(self, n: int) -> float:
        return (self.nb * 4 * 8.0) / n


def paired_t(a: list[float], b: list[float]) -> dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    md = sum(diffs) / n
    var = sum((d - md) ** 2 for d in diffs) / (n - 1)
    sd = math.sqrt(var)
    if sd == 0.0:
        return {"mean_diff": md, "sd_diff": 0.0, "t_stat": None, "deterministic": True, "df": n - 1, "significant": md != 0.0}
    t_val = md / (sd / math.sqrt(n))
    return {"mean_diff": md, "sd_diff": sd, "t_stat": t_val, "deterministic": False, "df": n - 1, "significant": abs(t_val) > T_CRIT_11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    names = ["binary_fuse8", "xor8", "bloom", "cuckoo8"]
    runs: dict[str, list[dict[str, float]]] = {k: [] for k in names}
    for seed in SEEDS:
        rng = random.Random(seed)
        pool = rng.sample(range(1, 10_000_000), N_KEYS + N_NEG)
        pos, neg = pool[:N_KEYS], pool[N_KEYS:]
        builders = {
            "binary_fuse8": lambda: BinaryFuse8Filter(pos),
            "xor8": lambda: Xor8Filter(pos),
            "bloom": lambda: BloomFilter(pos, 1.0 / 256.0),
            "cuckoo8": lambda: CuckooFilter8(pos, seed),
        }
        for name, fn in builders.items():
            t0 = time.perf_counter()
            flt = fn()
            build_ms = (time.perf_counter() - t0) * 1000.0
            fn_cnt = sum(1 for k in pos if not flt.contains(k))
            assert fn_cnt == 0, f"{name} false negative count={fn_cnt}"
            fp_cnt = sum(1 for k in neg if flt.contains(k))
            runs[name].append({
                "bpk": flt.bits_per_key(N_KEYS),
                "fpr_pct": (fp_cnt / N_NEG) * 100.0,
                "build_ms": build_ms,
                "fn": 0.0,
            })

    summary = {
        k: {
            "bpk_mean": sum(r["bpk"] for r in runs[k]) / len(runs[k]),
            "fpr_pct_mean": sum(r["fpr_pct"] for r in runs[k]) / len(runs[k]),
            "build_ms_mean": sum(r["build_ms"] for r in runs[k]) / len(runs[k]),
        }
        for k in names
    }
    t_bpk_bf_vs_xor = paired_t([r["bpk"] for r in runs["xor8"]], [r["bpk"] for r in runs["binary_fuse8"]])
    t_fpr_bf_vs_cuckoo = paired_t([r["fpr_pct"] for r in runs["cuckoo8"]], [r["fpr_pct"] for r in runs["binary_fuse8"]])
    t_bpk_bf_vs_bloom = paired_t([r["bpk"] for r in runs["bloom"]], [r["bpk"] for r in runs["binary_fuse8"]])

    # Honest verdict check: BinaryFuse8 beats Xor8 and Bloom on BPK at ~0.39% FPR; Cuckoo8 (48.8% load, 16.38 bpk) has ~4x higher FPR for 8-bit fp
    verdict = "成立" if (summary["binary_fuse8"]["bpk_mean"] < summary["xor8"]["bpk_mean"] and summary["binary_fuse8"]["bpk_mean"] < summary["bloom"]["bpk_mean"] and summary["binary_fuse8"]["fpr_pct_mean"] < 0.6) else "部分成立"

    res = {
        "n_keys": N_KEYS, "n_neg_queries": N_NEG, "seeds": SEEDS,
        "summary": summary,
        "tests": {
            "xor8_minus_bf8_bpk": t_bpk_bf_vs_xor,
            "bloom_minus_bf8_bpk": t_bpk_bf_vs_bloom,
            "cuckoo8_minus_bf8_fpr_pct": t_fpr_bf_vs_cuckoo,
        },
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.3), dpi=150)
    lbls = ["BinaryFuse8", "Xor8", "Bloom\n(p=1/256)", "Cuckoo8\n(4-slot)"]
    cols = ["#0284c7", "#6366f1", "#10b981", "#f59e0b"]
    bpks = [summary[k]["bpk_mean"] for k in names]
    fprs = [summary[k]["fpr_pct_mean"] for k in names]
    b1 = ax1.bar(lbls, bpks, color=cols, width=0.55)
    for b, v in zip(b1, bpks):
        ax1.text(b.get_x() + b.get_width()/2, v + 0.25, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    ax1.set_title("Space Overhead (Bits per Key, N=16000)")
    ax1.set_ylabel("Bits / Key")
    ax1.set_ylim(0, max(bpks) * 1.2)
    ax1.grid(True, axis="y", alpha=0.3)

    b2 = ax2.bar(lbls, fprs, color=cols, width=0.55)
    for b, v in zip(b2, fprs):
        ax2.text(b.get_x() + b.get_width()/2, v + 0.08, f"{v:.2f}%", ha="center", va="bottom", fontsize=9)
    ax2.set_title("Empirical FPR (10k neg queries, 12 seeds)")
    ax2.set_ylabel("FPR (%)")
    ax2.set_ylim(0, max(fprs) * 1.22)
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_dir / "results_chart.png")
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict}, bf8={summary['binary_fuse8']['bpk_mean']:.2f}bpk/{summary['binary_fuse8']['fpr_pct_mean']:.2f}%, xor8={summary['xor8']['bpk_mean']:.2f}bpk, bloom={summary['bloom']['bpk_mean']:.2f}bpk, cuckoo={summary['cuckoo8']['bpk_mean']:.2f}bpk/{summary['cuckoo8']['fpr_pct_mean']:.2f}%")


if __name__ == "__main__":
    main()
