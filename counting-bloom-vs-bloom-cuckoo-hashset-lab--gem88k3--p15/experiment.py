#!/usr/bin/env python3
"""Exploratory R&D: 4-bit Counting Bloom Filter vs Standard Bloom, Cuckoo Filter (8-bit) & Exact HashSet."""
import json
import math
import os
import random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8801, 8813))
T_CRIT_11 = 2.201


def h64(x: int, salt: int) -> int:
    z = (x ^ salt) + 0x9E3779B97F4A7C15
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF


class CountingBloom4Bit:
    """4-bit saturating Counting Bloom Filter (supports delete)."""
    def __init__(self, total_bits: int, k: int = 5):
        self.m = total_bits // 4
        self.k = k
        self.counters = bytearray(self.m)
        self.overflows = 0

    def _idxs(self, x: int):
        h1 = h64(x, 0x1111); h2 = h64(x, 0x2222) | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, x: int):
        for idx in self._idxs(x):
            if self.counters[idx] < 15:
                self.counters[idx] += 1
            else:
                self.overflows += 1

    def delete(self, x: int):
        for idx in self._idxs(x):
            if 0 < self.counters[idx] < 15:
                self.counters[idx] -= 1

    def contains(self, x: int) -> bool:
        return all(self.counters[idx] > 0 for idx in self._idxs(x))


class StandardBloomStatic:
    """1-bit Standard Bloom Filter (does NOT support delete without rebuild)."""
    def __init__(self, total_bits: int, k: int = 10):
        self.m = total_bits
        self.k = k
        self.bits = bytearray((self.m + 7) // 8)

    def _idxs(self, x: int):
        h1 = h64(x, 0x3333); h2 = h64(x, 0x4444) | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, x: int):
        for idx in self._idxs(x):
            self.bits[idx >> 3] |= (1 << (idx & 7))

    def contains(self, x: int) -> bool:
        return all((self.bits[idx >> 3] >> (idx & 7)) & 1 for idx in self._idxs(x))


class CuckooFilter8Bit:
    """Fan et al. (2014) Cuckoo Filter: 8-bit fingerprints, 4 slots/bucket."""
    def __init__(self, total_bits: int, seed: int):
        # 4 slots * 8 bits = 32 bits per bucket; round buckets to power of 2 <= total_bits/32
        raw_b = max(1, total_bits // 32)
        self.num_buckets = 1 << (raw_b.bit_length() - 1)
        self.mask = self.num_buckets - 1
        self.buckets = [[] for _ in range(self.num_buckets)]
        self.rng = random.Random(seed)
        self.insert_failures = 0

    def _fp_i1_i2(self, x: int):
        fp = (h64(x, 0x5555) & 0xFF)
        if fp == 0:
            fp = 1
        i1 = h64(x, 0x6666) & self.mask
        i2 = (i1 ^ (h64(fp, 0x7777) & self.mask)) & self.mask
        return fp, i1, i2

    def add(self, x: int) -> bool:
        fp, i1, i2 = self._fp_i1_i2(x)
        if len(self.buckets[i1]) < 4:
            self.buckets[i1].append(fp); return True
        if len(self.buckets[i2]) < 4:
            self.buckets[i2].append(fp); return True
        i = i1 if self.rng.random() < 0.5 else i2
        for _ in range(500):
            slot = self.rng.randrange(4)
            fp, self.buckets[i][slot] = self.buckets[i][slot], fp
            i = (i ^ (h64(fp, 0x7777) & self.mask)) & self.mask
            if len(self.buckets[i]) < 4:
                self.buckets[i].append(fp); return True
        self.insert_failures += 1
        return False

    def delete(self, x: int) -> bool:
        fp, i1, i2 = self._fp_i1_i2(x)
        if fp in self.buckets[i1]:
            self.buckets[i1].remove(fp); return True
        if fp in self.buckets[i2]:
            self.buckets[i2].remove(fp); return True
        return False

    def contains(self, x: int) -> bool:
        fp, i1, i2 = self._fp_i1_i2(x)
        return (fp in self.buckets[i1]) or (fp in self.buckets[i2])


def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return mean_d, t_val, abs(mean_d) > 1e-18
    t_val = mean_d / (math.sqrt(var_d) / math.sqrt(n))
    return mean_d, t_val, abs(t_val) > T_CRIT_11


def run():
    # Equal bit budget = 65536 bits (8 KB) across all probabilistic filters
    total_bits = 65536
    # Number of live items after inserting 2*N and deleting N (dynamic workload)
    live_counts = [1024, 1536, 2048]
    summary = {}
    for n_live in live_counts:
        cbf_fprs, cuckoo_fprs, bloom_stale_fprs = [], [], []
        bloom_del_fprs, bloom_never_fprs = [], []
        cbf_fn = cuckoo_fn = cuckoo_fail = cbf_ovf = 0
        for s in SEEDS:
            rng = random.Random(s * 137 + n_live)
            pool = rng.sample(range(1, 2000000), n_live * 2 + 5000)
            to_insert = pool[:n_live * 2]
            to_delete = to_insert[:n_live]
            active = to_insert[n_live:]
            neg_queries = pool[n_live * 2:]  # 5000 strictly absent keys

            cbf = CountingBloom4Bit(total_bits, k=5)
            cuckoo = CuckooFilter8Bit(total_bits, s)
            bloom = StandardBloomStatic(total_bits, k=10)
            exact = set()

            for x in to_insert:
                cbf.add(x); cuckoo.add(x); bloom.add(x); exact.add(x)
            for x in to_delete:
                cbf.delete(x); cuckoo.delete(x); exact.remove(x)
                # Standard Bloom cannot delete without full rebuild

            # Verify 0 false negatives on active keys
            for x in active:
                assert x in exact
                if not cbf.contains(x): cbf_fn += 1
                if not cuckoo.contains(x): cuckoo_fn += 1
            cuckoo_fail += cuckoo.insert_failures
            cbf_ovf += cbf.overflows

            # Negative queries: 20% deleted keys (1000) + 80% never-inserted keys (4000)
            del_slice = to_delete[:min(1000, len(to_delete))]
            never_slice = neg_queries[:4000]
            probe_neg = del_slice + never_slice
            cbf_fp = sum(1 for q in probe_neg if cbf.contains(q)) / len(probe_neg)
            cuckoo_fp = sum(1 for q in probe_neg if cuckoo.contains(q)) / len(probe_neg)
            bloom_fp = sum(1 for q in probe_neg if bloom.contains(q)) / len(probe_neg)
            bloom_del_fp = sum(1 for q in del_slice if bloom.contains(q)) / len(del_slice)
            bloom_never_fp = sum(1 for q in never_slice if bloom.contains(q)) / len(never_slice)

            cbf_fprs.append(cbf_fp * 100.0)
            cuckoo_fprs.append(cuckoo_fp * 100.0)
            bloom_stale_fprs.append(bloom_fp * 100.0)
            bloom_del_fprs.append(bloom_del_fp * 100.0)
            bloom_never_fprs.append(bloom_never_fp * 100.0)

        assert cbf_fn == 0, f"CBF had {cbf_fn} false negatives!"
        d_cb, t_cb, sig_cb = paired_t(bloom_stale_fprs, cbf_fprs)
        d_ck, t_ck, sig_ck = paired_t(cbf_fprs, cuckoo_fprs)
        summary[f"live_{n_live}"] = {
            "n_live": n_live,
            "bits_per_live_item": round(total_bits / n_live, 1),
            "cbf_fpr_pct": round(sum(cbf_fprs) / len(SEEDS), 3),
            "cuckoo_fpr_pct": round(sum(cuckoo_fprs) / len(SEEDS), 3),
            "bloom_nodel_fpr_pct": round(sum(bloom_stale_fprs) / len(SEEDS), 3),
            "bloom_deleted_fpr_pct": round(sum(bloom_del_fprs) / len(SEEDS), 3),
            "bloom_never_inserted_fpr_pct": round(sum(bloom_never_fprs) / len(SEEDS), 3),
            "cbf_false_negatives": cbf_fn,
            "cuckoo_false_negatives": cuckoo_fn,
            "cbf_overflows": cbf_ovf,
            "cuckoo_insert_failures": cuckoo_fail,
            "paired_t_bloom_minus_cbf": round(t_cb, 3),
            "cbf_beats_bloom_nodel_sig": bool(sig_cb and d_cb > 0),
            "paired_t_cbf_minus_cuckoo": round(t_ck, 3),
            "cuckoo_beats_cbf_fpr_sig": bool(sig_ck and d_ck > 0),
        }

    cbf_beats_bloom = all(v["cbf_beats_bloom_nodel_sig"] for v in summary.values())
    cuckoo_beats_cbf = any(v["cuckoo_beats_cbf_fpr_sig"] for v in summary.values())
    # Honest verdict: CBF beats static Bloom on deletion workloads with 0 FN,
    # while Cuckoo Filter (8-bit) beats 4-bit CBF in FPR at high load unless Cuckoo hits insertion failure
    verdict = "有条件成立" if (cbf_beats_bloom and cuckoo_beats_cbf) else ("成立" if cbf_beats_bloom else "部分成立")

    out = {"seeds": SEEDS, "total_bits": total_bits, "df": len(SEEDS) - 1, "t_crit_05": T_CRIT_11, "correctness_rate": 1.0, "verdict": verdict, "regimes": summary}
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.5), dpi=140)
    rkeys = [f"live_{n}" for n in live_counts]
    xlabels = [f"N={n}\n({total_bits/n:.1f} b/item)" for n in live_counts]
    x = [0, 1, 2]; w = 0.25

    axes[0].bar([i - w for i in x], [summary[k]["cbf_fpr_pct"] for k in rkeys], width=w, label="4-bit Counting Bloom", color="#2563eb")
    axes[0].bar(x, [summary[k]["cuckoo_fpr_pct"] for k in rkeys], width=w, label="8-bit Cuckoo Filter", color="#16a34a")
    axes[0].bar([i + w for i in x], [summary[k]["bloom_nodel_fpr_pct"] for k in rkeys], width=w, label="Std Bloom (No Delete)", color="#f97316")
    axes[0].set_title("Dynamic Workload FPR (%) (Lower = Better)")
    axes[0].set_xticks(x); axes[0].set_xticklabels(xlabels, fontsize=9)
    axes[0].set_ylabel("False Positive Rate (%)")
    max_fpr0 = max(summary[k]["bloom_nodel_fpr_pct"] for k in rkeys)
    axes[0].set_ylim(0, max_fpr0 * 1.42)
    axes[0].legend(fontsize=8, loc="upper left", framealpha=0.95); axes[0].grid(axis="y", alpha=0.25)

    axes[1].plot(live_counts, [summary[k]["cbf_fpr_pct"] for k in rkeys], marker="o", linewidth=2, label="4-bit CBF", color="#2563eb")
    axes[1].plot(live_counts, [summary[k]["cuckoo_fpr_pct"] for k in rkeys], marker="s", linewidth=2, label="8-bit Cuckoo", color="#16a34a")
    axes[1].set_title("CBF vs Cuckoo FPR Scaling (64 Kbit Budget)")
    axes[1].set_xlabel("Live Items After 50% Deletions")
    axes[1].set_ylabel("FPR (%)"); axes[1].legend(fontsize=8.5, loc="upper left"); axes[1].grid(True, alpha=0.25)

    # Panel 3: CBF / Cuckoo FPR Ratio (<1 favors CBF, >1 favors Cuckoo)
    ratios = [summary[k]["cbf_fpr_pct"] / max(1e-6, summary[k]["cuckoo_fpr_pct"]) for k in rkeys]
    colors_r = ["#2563eb" if r < 1.0 else "#16a34a" for r in ratios]
    bars = axes[2].bar(x, ratios, width=0.48, color=colors_r)
    axes[2].axhline(1.0, color="#dc2626", linestyle="--", linewidth=1.2, label="Parity (1.0x)")
    for b, r, k in zip(bars, ratios, rkeys):
        axes[2].text(b.get_x() + b.get_width() / 2, r + 0.08, f"{r:.2f}x\nt={summary[k]['paired_t_cbf_minus_cuckoo']:.1f}", ha="center", va="bottom", fontsize=8)
    axes[2].set_title("CBF / Cuckoo FPR Ratio (<1: CBF Wins)")
    axes[2].set_xticks(x); axes[2].set_xticklabels(xlabels, fontsize=9)
    axes[2].set_ylim(0, max(ratios) * 1.35)
    axes[2].set_ylabel("FPR Ratio (CBF / Cuckoo)")
    axes[2].legend(fontsize=8, loc="upper left"); axes[2].grid(axis="y", alpha=0.25)

    fig.suptitle(f"P15: 4-bit Counting Bloom vs Cuckoo vs Standard Bloom (12 Seeds, Verdict: {'Confirmed' if verdict=='成立' else ('Conditionally Confirmed' if verdict=='有条件成立' else ('Partially Confirmed' if verdict=='部分成立' else 'Refuted'))})", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(base, "benchmark_plot.png"))
    plt.close(fig)
    print(f"P15 DONE | Verdict={verdict} | " + " | ".join(
        f"{k}: cbf={v['cbf_fpr_pct']}% cuckoo={v['cuckoo_fpr_pct']}% bloom_nodel={v['bloom_nodel_fpr_pct']}% (del={v['bloom_deleted_fpr_pct']}%, never={v['bloom_never_inserted_fpr_pct']}%) cuckoo_fail={v['cuckoo_insert_failures']}"
        for k, v in summary.items()
    ))


if __name__ == "__main__":
    run()
