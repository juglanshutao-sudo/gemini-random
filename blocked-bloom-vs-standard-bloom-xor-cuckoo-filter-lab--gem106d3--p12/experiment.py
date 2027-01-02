#!/usr/bin/env python3
"""
Exploratory R&D Lab P12:
Cache-Line Blocked Bloom Filter vs Standard Bloom vs 4-Slot Cuckoo Filter vs Static XOR Filter.

Compares 4 probabilistic membership filters at equal bit budgets b in {8, 10, 12} bits/key
across 12 seeds (N=3600 keys, Q=4096 negative queries):
- 0% false-negative invariant verified on every seed
- Empirical False Positive Rate (FPR)
- Mean 64-byte cache-line accesses per negative lookup
- Paired t-test (df=11, t_crit=2.201) and honest official verdict.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
import struct
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = list(range(201, 213))  # 12 seeds
N_KEYS = 3600
N_NEG_QUERIES = 4096
BUDGETS = [8, 10, 12]  # bits per key
T_CRIT_11 = 2.201


def _hash64(key: int, seed: int) -> Tuple[int, int]:
    digest = hashlib.blake2b(struct.pack("<QQ", key, seed), digest_size=16).digest()
    return struct.unpack("<QQ", digest)


class StandardBloom:
    def __init__(self, n: int, bits_per_key: int, seed: int):
        self.m = n * bits_per_key
        self.k = max(1, int(round(bits_per_key * math.log(2))))
        self.seed = seed
        self.bits = bytearray((self.m + 7) // 8)

    def add(self, key: int) -> None:
        h1, h2 = _hash64(key, self.seed)
        h2 |= 1
        m = self.m
        bits = self.bits
        for i in range(self.k):
            pos = (h1 + i * h2) % m
            bits[pos >> 3] |= 1 << (pos & 7)

    def query(self, key: int) -> Tuple[bool, int]:
        h1, h2 = _hash64(key, self.seed)
        h2 |= 1
        m = self.m
        bits = self.bits
        lines = set()
        for i in range(self.k):
            pos = (h1 + i * h2) % m
            lines.add(pos >> 9)  # 512 bits = 64-byte cache line
            if not (bits[pos >> 3] & (1 << (pos & 7))):
                return False, len(lines)
        return True, len(lines)


class BlockedBloom512:
    """Putze et al. (2009) 512-bit (64-byte cache-line) Blocked Bloom Filter."""
    def __init__(self, n: int, bits_per_key: int, seed: int):
        total_bits = n * bits_per_key
        self.num_blocks = max(1, total_bits // 512)
        self.k = max(1, int(round(bits_per_key * math.log(2))))
        self.seed = seed
        self.blocks = [0] * self.num_blocks

    def add(self, key: int) -> None:
        h1, h2 = _hash64(key, self.seed)
        b_idx = h1 % self.num_blocks
        mask = 0
        # Derive k independent bit positions inside [0, 511] via Kirsch-Mitzenmacher double hashing
        a = h2 & 0xFFFFFFFF
        b = ((h2 >> 32) & 0xFFFFFFFF) | 1
        for i in range(self.k):
            mask |= 1 << ((a + i * b) & 511)
        self.blocks[b_idx] |= mask

    def query(self, key: int) -> Tuple[bool, int]:
        h1, h2 = _hash64(key, self.seed)
        b_idx = h1 % self.num_blocks
        block = self.blocks[b_idx]
        a = h2 & 0xFFFFFFFF
        b = ((h2 >> 32) & 0xFFFFFFFF) | 1
        for i in range(self.k):
            if not (block & (1 << ((a + i * b) & 511))):
                return False, 1  # Strictly 1 cache line!
        return True, 1


class CuckooFilter4:
    """Fan et al. (2014) 4-slot Cuckoo Filter sized to ~bits_per_key."""
    def __init__(self, n: int, bits_per_key: int, seed: int):
        # Load factor ~0.88 -> total slots = next pow2(n / 0.88), buckets = slots / 4
        target_buckets = max(1, int(math.ceil(n / (4 * 0.88))))
        self.num_buckets = 1 << (target_buckets - 1).bit_length()
        self.mask = self.num_buckets - 1
        # Choose fingerprint bits so total bits / n <= bits_per_key
        total_slots = self.num_buckets * 4
        self.fp_bits = max(4, min(16, int(round((n * bits_per_key) / total_slots))))
        self.fp_mask = (1 << self.fp_bits) - 1
        self.seed = seed
        self.buckets: List[List[int]] = [[] for _ in range(self.num_buckets)]
        self.rng = random.Random(seed + 999)

    def _fp(self, h2: int) -> int:
        fp = h2 & self.fp_mask
        return fp if fp != 0 else 1

    def _alt(self, i1: int, fp: int) -> int:
        fh = ((fp * 0x5BD1E995) ^ (fp >> 7)) & self.mask
        return (i1 ^ fh) & self.mask

    def add(self, key: int) -> bool:
        h1, h2 = _hash64(key, self.seed)
        fp = self._fp(h2)
        i1 = h1 & self.mask
        i2 = self._alt(i1, fp)
        if len(self.buckets[i1]) < 4:
            self.buckets[i1].append(fp)
            return True
        if len(self.buckets[i2]) < 4:
            self.buckets[i2].append(fp)
            return True
        idx = i1 if self.rng.random() < 0.5 else i2
        for _ in range(500):
            slot = self.rng.randrange(4)
            fp, self.buckets[idx][slot] = self.buckets[idx][slot], fp
            idx = self._alt(idx, fp)
            if len(self.buckets[idx]) < 4:
                self.buckets[idx].append(fp)
                return True
        return False

    def query(self, key: int) -> Tuple[bool, int]:
        h1, h2 = _hash64(key, self.seed)
        fp = self._fp(h2)
        i1 = h1 & self.mask
        if fp in self.buckets[i1]:
            return True, 1
        i2 = self._alt(i1, fp)
        if fp in self.buckets[i2]:
            return True, 2
        return False, 2


class XorFilter:
    """Graf & Lemire (2020) Static 3-hash XOR Filter (1.23*n slots)."""
    def __init__(self, keys: List[int], bits_per_key: int, seed: int):
        n = len(keys)
        # Total slots c = floor(1.23 * n) + 32, rounded to multiple of 3
        self.seg_len = max(16, int(math.ceil((1.23 * n + 32) / 3.0)))
        self.size = 3 * self.seg_len
        self.fp_bits = max(4, min(16, int(round(bits_per_key / 1.23))))
        self.fp_mask = (1 << self.fp_bits) - 1
        self.seed = seed
        self.fingerprints = [0] * self.size
        self._build(keys)

    def _hashes(self, key: int, s: int) -> Tuple[int, int, int, int]:
        h1, h2 = _hash64(key, s)
        b0 = h1 % self.seg_len
        b1 = self.seg_len + ((h1 >> 21) % self.seg_len)
        b2 = 2 * self.seg_len + ((h1 >> 42) % self.seg_len)
        fp = h2 & self.fp_mask
        return b0, b1, b2, fp

    def _build(self, keys: List[int]) -> None:
        for attempt in range(25):
            cur_seed = self.seed + attempt * 7919
            deg = [0] * self.size
            xors = [0] * self.size
            for k in keys:
                b0, b1, b2, _ = self._hashes(k, cur_seed)
                deg[b0] += 1; xors[b0] ^= k
                deg[b1] += 1; xors[b1] ^= k
                deg[b2] += 1; xors[b2] ^= k
            queue = [i for i in range(self.size) if deg[i] == 1]
            stack: List[Tuple[int, int]] = []
            q_head = 0
            while q_head < len(queue):
                idx = queue[q_head]
                q_head += 1
                if deg[idx] != 1:
                    continue
                k = xors[idx]
                stack.append((k, idx))
                b0, b1, b2, _ = self._hashes(k, cur_seed)
                for b in (b0, b1, b2):
                    deg[b] -= 1
                    xors[b] ^= k
                    if deg[b] == 1:
                        queue.append(b)
            if len(stack) == len(keys):
                self.seed = cur_seed
                fps = [0] * self.size
                for k, target in reversed(stack):
                    b0, b1, b2, fp = self._hashes(k, cur_seed)
                    fps[target] = fp ^ fps[b0] ^ fps[b1] ^ fps[b2]
                self.fingerprints = fps
                return
        raise RuntimeError("XOR filter peeling failed after 25 attempts")

    def query(self, key: int) -> Tuple[bool, int]:
        b0, b1, b2, fp = self._hashes(key, self.seed)
        hit = (self.fingerprints[b0] ^ self.fingerprints[b1] ^ self.fingerprints[b2]) == fp
        # 3 independent segments -> 3 cache lines
        return hit, 3


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    m = statistics.mean(diffs)
    s = statistics.stdev(diffs)
    return m, (m / (s / math.sqrt(len(diffs))) if s > 0 else (float("inf") if m != 0 else 0.0))


def run_experiment() -> dict:
    methods = ["blocked_bloom", "standard_bloom", "cuckoo4", "xor_filter"]
    results: Dict[str, dict] = {"budgets": {}, "seeds": SEEDS, "n_keys": N_KEYS, "n_neg_queries": N_NEG_QUERIES}

    for b in BUDGETS:
        raw: Dict[str, Dict[str, List[float]]] = {
            m: {"fpr": [], "cache_lines": [], "query_us": []} for m in methods
        }
        for seed in SEEDS:
            rng = random.Random(seed * 100 + b)
            keys = rng.sample(range(1, 10**9), N_KEYS)
            key_set = set(keys)
            neg_queries = []
            while len(neg_queries) < N_NEG_QUERIES:
                cand = rng.randrange(1, 10**9)
                if cand not in key_set:
                    neg_queries.append(cand)

            sb = StandardBloom(N_KEYS, b, seed)
            bb = BlockedBloom512(N_KEYS, b, seed)
            ck = CuckooFilter4(N_KEYS, b, seed)
            for k in keys:
                sb.add(k)
                bb.add(k)
                assert ck.add(k), f"Cuckoo insert failed at seed={seed}, b={b}"
            xf = XorFilter(keys, b, seed)

            # Verify 0% false negatives on ALL positive keys
            for k in keys:
                assert sb.query(k)[0]
                assert bb.query(k)[0]
                assert ck.query(k)[0]
                assert xf.query(k)[0]

            for name, obj in [("blocked_bloom", bb), ("standard_bloom", sb), ("cuckoo4", ck), ("xor_filter", xf)]:
                t0 = time.perf_counter()
                fps = 0
                lines_sum = 0
                for q in neg_queries:
                    hit, cl = obj.query(q)
                    if hit:
                        fps += 1
                    lines_sum += cl
                t1 = time.perf_counter()
                raw[name]["fpr"].append(fps / N_NEG_QUERIES)
                raw[name]["cache_lines"].append(lines_sum / N_NEG_QUERIES)
                raw[name]["query_us"].append((t1 - t0) * 1e6 / N_NEG_QUERIES)

        actual_bpk = {
            "blocked_bloom": round((bb.num_blocks * 512) / N_KEYS, 3),
            "standard_bloom": round(sb.m / N_KEYS, 3),
            "cuckoo4": round((ck.num_buckets * 4 * ck.fp_bits) / N_KEYS, 3),
            "xor_filter": round((xf.size * xf.fp_bits) / N_KEYS, 3),
        }
        summary = {}
        for m in methods:
            summary[m] = {
                "actual_bits_per_key": actual_bpk[m],
                "fpr_mean": round(statistics.mean(raw[m]["fpr"]), 6),
                "fpr_std": round(statistics.stdev(raw[m]["fpr"]), 6),
                "cache_lines_mean": round(statistics.mean(raw[m]["cache_lines"]), 4),
                "cache_lines_std": round(statistics.stdev(raw[m]["cache_lines"]), 4),
                "query_us_mean": round(statistics.mean(raw[m]["query_us"]), 4),
                "query_us_std": round(statistics.stdev(raw[m]["query_us"]), 4),
            }
        results["budgets"][str(b)] = {"summary": summary, "raw": raw}

    # Evaluate primary hypothesis at b=10 bits/key
    r10 = results["budgets"]["10"]["raw"]
    cl_bb = r10["blocked_bloom"]["cache_lines"]
    cl_sb = r10["standard_bloom"]["cache_lines"]
    fpr_bb = r10["blocked_bloom"]["fpr"]
    fpr_sb = r10["standard_bloom"]["fpr"]

    cl_red_pct = (statistics.mean(cl_sb) - statistics.mean(cl_bb)) / statistics.mean(cl_sb) * 100.0
    fpr_ratio = statistics.mean(fpr_bb) / max(1e-9, statistics.mean(fpr_sb))
    _, t_cl = paired_t(cl_sb, cl_bb)
    _, t_fpr = paired_t(fpr_bb, fpr_sb)

    cond_cl = (cl_red_pct >= 45.0) and (t_cl > T_CRIT_11)
    cond_fpr = fpr_ratio <= 1.60

    if cond_cl and cond_fpr:
        verdict = "成立"
    elif cond_cl:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    results["hypothesis_test"] = {
        "eval_bits_per_key": 10,
        "cache_line_reduction_pct_vs_std_bloom": round(cl_red_pct, 2),
        "t_stat_cache_lines_sb_minus_bb": round(t_cl, 3),
        "fpr_ratio_bb_over_sb": round(fpr_ratio, 3),
        "t_stat_fpr_bb_minus_sb": round(t_fpr, 3),
        "df": 11,
        "t_crit_alpha005": T_CRIT_11,
        "cond_cache_lines_ge_45pct": cond_cl,
        "cond_fpr_ratio_le_1_6x": cond_fpr,
        "official_verdict": verdict,
    }
    return results


def make_plot(res: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=160)
    b_strs = [str(b) for b in BUDGETS]
    x = np.arange(len(BUDGETS))
    styles = [
        ("blocked_bloom", "Blocked Bloom (512b)", "#2563eb", "o"),
        ("standard_bloom", "Standard Bloom", "#dc2626", "s"),
        ("cuckoo4", "Cuckoo (4-slot)", "#059669", "^"),
        ("xor_filter", "Static XOR Filter", "#7c3aed", "D"),
    ]

    # Panel 1: FPR vs Bits/Key (log scale)
    ax = axes[0]
    for m, lbl, col, mk in styles:
        ys = [max(1e-5, res["budgets"][b]["summary"][m]["fpr_mean"] * 100) for b in b_strs]
        ax.plot(x, ys, label=lbl, color=col, marker=mk, linewidth=2)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b} b/key" for b in BUDGETS])
    ax.set_ylabel("False Positive Rate (%, log scale)")
    ax.set_title("A. Empirical FPR vs Memory Budget")
    ax.grid(True, which="both", linestyle="--", alpha=0.35)
    ax.legend(fontsize=8, loc="lower left")

    # Panel 2: Cache-Line Accesses per Negative Query at 10 bits/key
    ax = axes[1]
    s10 = res["budgets"]["10"]["summary"]
    m_keys = ["blocked_bloom", "standard_bloom", "cuckoo4", "xor_filter"]
    m_lbls = ["Blocked\nBloom", "Standard\nBloom", "Cuckoo\n4-slot", "Static\nXOR"]
    cols = ["#2563eb", "#dc2626", "#059669", "#7c3aed"]
    vals = [s10[k]["cache_lines_mean"] for k in m_keys]
    errs = [s10[k]["cache_lines_std"] for k in m_keys]
    bars = ax.bar(np.arange(4), vals, yerr=errs, color=cols, capsize=4, alpha=0.9)
    for b_bar, v in zip(bars, vals):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2, v + 0.08, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(np.arange(4))
    ax.set_xticklabels(m_lbls, fontsize=8.5)
    ax.set_ylabel("Mean 64B Cache Lines / Negative Query")
    ax.set_title("B. Memory Locality at 10 bits/key")
    ax.set_ylim(0, max(vals) * 1.25)
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)

    # Panel 3: FPR vs Cache Lines Trade-off Frontier at 10 bits/key
    ax = axes[2]
    for m, lbl, col, mk in styles:
        cx = s10[m]["cache_lines_mean"]
        fy = s10[m]["fpr_mean"] * 100
        ax.scatter([cx], [fy], color=col, marker=mk, s=90, label=lbl, zorder=5)
        ax.annotate(lbl.split(" ")[0], (cx, fy), textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.set_xlabel("Mean 64B Cache Lines / Negative Query")
    ax.set_ylabel("False Positive Rate (%)")
    ax.set_title("C. Pareto Frontier at 10 bits/key")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.set_xlim(0.7, 3.6)

    v_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}.get(res["hypothesis_test"]["official_verdict"], "UNKNOWN")
    fig.suptitle(
        f"Probabilistic Membership Filters (12 Seeds, N=3600) — Verdict: {v_en}",
        fontsize=11, fontweight="bold"
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    res = run_experiment()
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(res, out_dir / "benchmark_plot.png")
    ht = res["hypothesis_test"]
    s10 = res["budgets"]["10"]["summary"]
    print(
        f"P12_DONE: verdict={ht['official_verdict']} | "
        f"cl_red={ht['cache_line_reduction_pct_vs_std_bloom']}% (t={ht['t_stat_cache_lines_sb_minus_bb']}) | "
        f"fpr_ratio={ht['fpr_ratio_bb_over_sb']}x | "
        f"bb_fpr={s10['blocked_bloom']['fpr_mean']*100:.2f}% sb_fpr={s10['standard_bloom']['fpr_mean']*100:.2f}% "
        f"ck_fpr={s10['cuckoo4']['fpr_mean']*100:.2f}% xor_fpr={s10['xor_filter']['fpr_mean']*100:.2f}%"
    )


if __name__ == "__main__":
    main()
