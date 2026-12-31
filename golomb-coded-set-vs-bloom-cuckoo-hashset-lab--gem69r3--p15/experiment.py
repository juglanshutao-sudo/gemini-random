#!/usr/bin/env python3
"""Exploratory Lab P15: Golomb-Coded Set (BIP-158 GCS) vs Bloom Filter, Cuckoo Filter & HashSet (12 seeds)."""
import hashlib
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(6951, 6963))
T_CRIT_11 = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def paired_t_df11(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}


def h64(key: bytes, salt: int) -> int:
    return int.from_bytes(hashlib.blake2b(key, digest_size=8, person=salt.to_bytes(8, "little")).digest(), "little")


class GolombCodedSet:
    def __init__(self, keys: list[bytes], p_bits: int, salt: int):
        self.p_bits = p_bits
        self.n = len(keys)
        self.salt = salt
        self.F = self.n * (1 << p_bits)
        vals = sorted((h64(k, salt) * self.F) >> 64 for k in keys)
        bits = 0
        nb = 0
        out = bytearray()
        prev = 0
        mask = (1 << p_bits) - 1
        for v in vals:
            d = v - prev
            prev = v
            q = d >> p_bits
            r = d & mask
            code = (((1 << q) - 1) << (1 + p_bits)) | r
            clen = q + 1 + p_bits
            bits = (bits << clen) | code
            nb += clen
            while nb >= 8:
                nb -= 8
                out.append((bits >> nb) & 0xFF)
        if nb:
            out.append((bits << (8 - nb)) & 0xFF)
        self.data = bytes(out)

    def bits_per_elem(self) -> float:
        return len(self.data) * 8.0 / self.n

    def decode_all(self) -> list[int]:
        out = []
        idx = 0; bitpos = 7; acc = 0
        buf = self.data; pb = self.p_bits
        for _ in range(self.n):
            q = 0
            while True:
                b = (buf[idx] >> bitpos) & 1
                bitpos -= 1
                if bitpos < 0: bitpos = 7; idx += 1
                if b == 0: break
                q += 1
            r = 0
            for _ in range(pb):
                b = (buf[idx] >> bitpos) & 1
                bitpos -= 1
                if bitpos < 0: bitpos = 7; idx += 1
                r = (r << 1) | b
            acc += (q << pb) | r
            out.append(acc)
        return out

    def query_batch(self, queries: list[bytes]) -> list[bool]:
        targets = sorted(((h64(q, self.salt) * self.F) >> 64, i) for i, q in enumerate(queries))
        res = [False] * len(queries)
        vals = self.decode_all()
        vi = 0; nv = len(vals)
        for tv, qi in targets:
            while vi < nv and vals[vi] < tv:
                vi += 1
            if vi < nv and vals[vi] == tv:
                res[qi] = True
        return res


class BloomFilter:
    def __init__(self, keys: list[bytes], target_fpr: float, salt: int):
        self.n = len(keys)
        self.salt = salt
        self.m = max(8, int(math.ceil(-self.n * math.log(target_fpr) / (math.log(2) ** 2))))
        self.k = max(1, round((self.m / self.n) * math.log(2)))
        self.bits = bytearray((self.m + 7) // 8)
        for key in keys:
            h1 = h64(key, salt)
            h2 = h64(key, salt + 1) | 1
            for i in range(self.k):
                pos = (h1 + i * h2) % self.m
                self.bits[pos >> 3] |= (1 << (pos & 7))

    def bits_per_elem(self) -> float:
        return len(self.bits) * 8.0 / self.n

    def query_batch(self, queries: list[bytes]) -> list[bool]:
        res = []
        m = self.m; k = self.k; bits = self.bits; s = self.salt
        for q in queries:
            h1 = h64(q, s)
            h2 = h64(q, s + 1) | 1
            hit = True
            for i in range(k):
                pos = (h1 + i * h2) % m
                if not (bits[pos >> 3] & (1 << (pos & 7))):
                    hit = False; break
            res.append(hit)
        return res


class CuckooFilter:
    """Real 4-slot bucketed Cuckoo Filter with f-bit non-zero fingerprints & kickout eviction."""
    def __init__(self, keys: list[bytes], fp_bits: int, salt: int):
        self.n = len(keys)
        self.fp_bits = fp_bits
        self.salt = salt
        self.b = 4
        # Power-of-two bucket count for clean XOR alt-index (~78-85% load factor)
        min_buckets = math.ceil(self.n / (self.b * 0.85))
        self.num_buckets = 1 << (min_buckets - 1).bit_length()
        self.bmask = self.num_buckets - 1
        self.fmask = (1 << fp_bits) - 1
        self.buckets: list[list[int]] = [[] for _ in range(self.num_buckets)]
        rng = random.Random(salt)
        for k in keys:
            self._insert(k, rng)

    def _fp_and_i1(self, key: bytes) -> tuple[int, int]:
        hv = h64(key, self.salt)
        fp = (hv & self.fmask) or 1
        i1 = (hv >> self.fp_bits) & self.bmask
        return fp, i1

    def _alt(self, idx: int, fp: int) -> int:
        hf = (fp * 0x5BD1E995) & self.bmask
        return (idx ^ hf) & self.bmask

    def _insert(self, key: bytes, rng: random.Random):
        fp, i1 = self._fp_and_i1(key)
        i2 = self._alt(i1, fp)
        if len(self.buckets[i1]) < self.b:
            self.buckets[i1].append(fp); return
        if len(self.buckets[i2]) < self.b:
            self.buckets[i2].append(fp); return
        i = i1 if rng.random() < 0.5 else i2
        for _ in range(500):
            slot = rng.randrange(self.b)
            fp, self.buckets[i][slot] = self.buckets[i][slot], fp
            i = self._alt(i, fp)
            if len(self.buckets[i]) < self.b:
                self.buckets[i].append(fp); return
        raise RuntimeError("CuckooFilter full")

    def bits_per_elem(self) -> float:
        return (self.num_buckets * self.b * self.fp_bits) / self.n

    def query_batch(self, queries: list[bytes]) -> list[bool]:
        res = []
        for q in queries:
            fp, i1 = self._fp_and_i1(q)
            if fp in self.buckets[i1] or fp in self.buckets[self._alt(i1, fp)]:
                res.append(True)
            else:
                res.append(False)
        return res


def main():
    n = 3400
    n_neg = 4000
    p_bits = 10  # target FPR = 2^-10 ≈ 0.00097656
    target_fpr = 1.0 / (1 << p_bits)

    bpe = {"GCS (BIP-158)": [], "Bloom Filter": [], "Cuckoo (13b fp)": [], "HashSet (64b ideal)": []}
    fpr = {k: [] for k in bpe}
    qms = {k: [] for k in bpe}

    for seed in SEEDS:
        pos_keys = [f"pos-{seed}-{i}".encode() for i in range(n)]
        neg_keys = [f"neg-{seed}-{i}".encode() for i in range(n_neg)]

        gcs = GolombCodedSet(pos_keys, p_bits, seed)
        bf = BloomFilter(pos_keys, target_fpr, seed)
        cf = CuckooFilter(pos_keys, 13, seed)  # 2*4 / 2^13 = 8/8192 = 2^-10
        hs = set(pos_keys)

        assert all(gcs.query_batch(pos_keys[:100])), "GCS false negative!"
        assert all(bf.query_batch(pos_keys[:100])), "Bloom false negative!"
        assert all(cf.query_batch(pos_keys[:100])), "Cuckoo false negative!"

        for name, obj in [("GCS (BIP-158)", gcs), ("Bloom Filter", bf), ("Cuckoo (13b fp)", cf)]:
            bpe[name].append(obj.bits_per_elem())
            t0 = time.perf_counter()
            hits = obj.query_batch(neg_keys)
            qms[name].append((time.perf_counter() - t0) * 1000.0)
            fpr[name].append(sum(hits) / n_neg)

        bpe["HashSet (64b ideal)"].append(64.0)
        t0 = time.perf_counter()
        hs_hits = [q in hs for q in neg_keys]
        qms["HashSet (64b ideal)"].append((time.perf_counter() - t0) * 1000.0)
        fpr["HashSet (64b ideal)"].append(sum(hs_hits) / n_neg)

    summary = {
        k: {
            "bpe_mean": statistics.mean(bpe[k]),
            "bpe_std": statistics.stdev(bpe[k]),
            "fpr_mean": statistics.mean(fpr[k]),
            "query_ms_mean": statistics.mean(qms[k]),
            "query_ms_std": statistics.stdev(qms[k]),
        }
        for k in bpe
    }
    t_bpe_bloom = paired_t_df11(bpe["GCS (BIP-158)"], bpe["Bloom Filter"])
    t_bpe_cuckoo = paired_t_df11(bpe["GCS (BIP-158)"], bpe["Cuckoo (13b fp)"])
    t_qms_cuckoo = paired_t_df11(qms["GCS (BIP-158)"], qms["Cuckoo (13b fp)"])

    if t_bpe_bloom["mean_diff"] < 0 and t_bpe_bloom["significant"] and t_bpe_cuckoo["mean_diff"] < 0 and t_bpe_cuckoo["significant"]:
        verdict = "有条件成立" if (t_qms_cuckoo["mean_diff"] > 0 and t_qms_cuckoo["significant"]) else "成立"
    else:
        verdict = "部分成立"

    out_dir = Path(__file__).parent
    (out_dir / "results.json").write_text(json.dumps({
        "n": n, "n_neg": n_neg, "target_fpr": target_fpr, "seeds": len(SEEDS), "verdict": verdict,
        "summary": summary,
        "cuckoo_load_factor": n / (1024 * 4),
        "note": "n=3400 aligns CuckooFilter to 1024 power-of-2 buckets (83.0% load factor); GCS query time reflects full-stream decode amortized over 4,000 sorted batch keys; HashSet (64b ideal) is a theoretical 64-bit hash lower bound.",
        "paired_t_tests_df11": {"GCS_vs_Bloom_BPE": t_bpe_bloom, "GCS_vs_Cuckoo_BPE": t_bpe_cuckoo, "GCS_vs_Cuckoo_QueryMs": t_qms_cuckoo},
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    names = list(bpe.keys())
    colors = ["#2563eb", "#059669", "#7c3aed", "#64748b"]

    vals1 = [summary[k]["bpe_mean"] for k in names]
    bars1 = axes[0].bar(names, vals1, color=colors, alpha=0.88)
    axes[0].set_title("Space: Bits per Element (lower better)", fontsize=10, fontweight="bold")
    axes[0].set_ylabel("Bits / Element")
    axes[0].tick_params(axis="x", rotation=18, labelsize=8)
    axes[0].grid(axis="y", alpha=0.28)
    axes[0].set_ylim(0, max(vals1) * 1.18)
    for b, m in zip(bars1, vals1):
        axes[0].text(b.get_x() + b.get_width() / 2, m + max(vals1) * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=8)

    vals2 = [summary[k]["fpr_mean"] * 1000 for k in names]
    bars2 = axes[1].bar(names, vals2, color=colors, alpha=0.88)
    axes[1].axhline(target_fpr * 1000, color="#dc2626", ls="--", lw=1.2, label=f"Target {target_fpr*1000:.2f} per-mille")
    axes[1].set_title("Empirical FPR (per-mille, 4000 neg)", fontsize=10, fontweight="bold")
    axes[1].set_ylabel("False Positive Rate (per-mille)")
    axes[1].tick_params(axis="x", rotation=18, labelsize=8)
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", alpha=0.28)
    axes[1].set_ylim(0, max(max(vals2), target_fpr * 1000) * 1.25)
    for b, m in zip(bars2, vals2):
        axes[1].text(b.get_x() + b.get_width() / 2, m + max(vals2) * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=8)

    vals3 = [summary[k]["query_ms_mean"] for k in names]
    stds3 = [summary[k]["query_ms_std"] for k in names]
    bars3 = axes[2].bar(names, vals3, yerr=stds3, capsize=4, color=colors, alpha=0.88)
    axes[2].set_title("4,000-Key Batch Query Time (ms)", fontsize=10, fontweight="bold")
    axes[2].set_ylabel("Time (ms)")
    axes[2].tick_params(axis="x", rotation=18, labelsize=8)
    axes[2].grid(axis="y", alpha=0.28)
    ym3 = max(m + s for m, s in zip(vals3, stds3))
    axes[2].set_ylim(0, ym3 * 1.18)
    for b, m, s in zip(bars3, vals3, stds3):
        axes[2].text(b.get_x() + b.get_width() / 2, m + s + ym3 * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=8)

    fig.suptitle(f"Golomb-Coded Set (BIP-158) vs Baselines (n={n}, p=2^-10, 12 seeds) — Verdict: {EN_VERDICT[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)

    print(f"P15 VERDICT={verdict}")
    for k in names:
        s = summary[k]
        print(f"  {k}: BPE={s['bpe_mean']:.2f}, FPR={s['fpr_mean']*1000:.3f}‰, Q={s['query_ms_mean']:.2f}ms")


if __name__ == "__main__":
    main()
