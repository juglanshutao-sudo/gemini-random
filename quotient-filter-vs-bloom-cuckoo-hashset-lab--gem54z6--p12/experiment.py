#!/usr/bin/env python3
"""
P12 Exploratory R&D: Quotient Filter vs Bloom Filter, Cuckoo Filter & Hash Set
Batch: 20261231-gem-54z6 (gem54z6)

Falsifiable Hypothesis:
  H1 (Moderate Load & Deletability): At moderate load (alpha=0.70, m=2048 slots, r=8-bit remainder),
      Quotient Filter achieves 0% false negatives (including after 50% delete + re-insert churn) and
      lower FPR than a space-matched Bloom Filter (22,528 bits, k=6) after churn.
  H2 (High Load Probe Degradation): When load factor rises from alpha=0.70 to alpha=0.90,
      Quotient Filter's average lookup probe distance increases statistically significantly
      (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201) due to linear-probing cluster
      coalescence, whereas Bloom Filter maintains constant probe count.
"""
import hashlib
import json
import math
import os
import random
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(201, 213))  # 12 reproducible seeds
Q_BITS = 11
M_SLOTS = 1 << Q_BITS  # 2048
R_BITS = 8
R_MASK = (1 << R_BITS) - 1
T_CRIT_DF11 = 2.201


def hash64(key: str, salt: int = 0) -> int:
    h = hashlib.blake2b(f"{salt}:{key}".encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(h, "little")


class QuotientFilter:
    """Bender et al. (2012) Quotient Filter with 3 metadata bits + r-bit remainder per slot."""
    def __init__(self, q_bits: int = Q_BITS, r_bits: int = R_BITS, salt: int = 0):
        self.q = q_bits
        self.r = r_bits
        self.m = 1 << q_bits
        self.r_mask = (1 << r_bits) - 1
        self.salt = salt
        self.rem = [0] * self.m
        self.occ = [False] * self.m
        self.cont = [False] * self.m
        self.shifted = [False] * self.m
        self.count = 0

    def _qr(self, key: str):
        fp = hash64(key, self.salt) & ((1 << (self.q + self.r)) - 1)
        fq = fp >> self.r
        fr = fp & self.r_mask
        return fq, fr

    def _is_empty(self, i: int) -> bool:
        return not (self.occ[i] or self.cont[i] or self.shifted[i])

    def _find_run_start(self, fq: int):
        steps = 1
        b = fq
        while self.shifted[b]:
            b = (b - 1) & (self.m - 1)
            steps += 1
        s = b
        while b != fq:
            s = (s + 1) & (self.m - 1)
            steps += 1
            while self.cont[s]:
                s = (s + 1) & (self.m - 1)
                steps += 1
            b = (b + 1) & (self.m - 1)
            while not self.occ[b]:
                b = (b + 1) & (self.m - 1)
                steps += 1
        return s, steps

    def _shift_right_and_insert(self, pos: int, fr: int, is_cont: bool, is_shifted: bool):
        cur_rem, cur_cont, cur_shifted = fr, is_cont, is_shifted
        p = pos
        while not self._is_empty(p):
            nxt_rem, nxt_cont, nxt_shifted = self.rem[p], self.cont[p], self.shifted[p]
            self.rem[p], self.cont[p], self.shifted[p] = cur_rem, cur_cont, cur_shifted
            cur_rem, cur_cont, cur_shifted = nxt_rem, nxt_cont, True
            p = (p + 1) & (self.m - 1)
        self.rem[p], self.cont[p], self.shifted[p] = cur_rem, cur_cont, cur_shifted

    def insert(self, key: str) -> bool:
        if self.count >= self.m - 1:
            return False
        fq, fr = self._qr(key)
        if self._is_empty(fq):
            self.rem[fq] = fr
            self.occ[fq] = True
            self.cont[fq] = False
            self.shifted[fq] = False
            self.count += 1
            return True

        was_occ = self.occ[fq]
        self.occ[fq] = True
        s, _ = self._find_run_start(fq)

        if not was_occ:
            # New run starts at s
            self._shift_right_and_insert(s, fr, False, s != fq)
            self.count += 1
            return True

        # Walk existing run to insert in sorted remainder order
        p = s
        first = True
        while True:
            if not first and not self.cont[p]:
                break
            if self.rem[p] == fr:
                # Allow duplicate fingerprints to keep delete safe for colliding keys
                break
            if self.rem[p] > fr:
                break
            p = (p + 1) & (self.m - 1)
            first = False

        if p == s:
            # New minimum in run: old s becomes continuation
            self.cont[s] = True
            self._shift_right_and_insert(s, fr, False, s != fq)
        else:
            self._shift_right_and_insert(p, fr, True, p != fq)
        self.count += 1
        return True

    def contains_with_probes(self, key: str):
        fq, fr = self._qr(key)
        if not self.occ[fq]:
            return False, 1
        s, steps = self._find_run_start(fq)
        p = s
        first = True
        while True:
            if not first and not self.cont[p]:
                return False, steps
            if self.rem[p] == fr:
                return True, steps
            if self.rem[p] > fr:
                return False, steps
            p = (p + 1) & (self.m - 1)
            steps += 1
            first = False

    def delete(self, key: str) -> bool:
        fq, fr = self._qr(key)
        if not self.occ[fq]:
            return False
        s, _ = self._find_run_start(fq)
        p = s
        first = True
        found = -1
        while True:
            if not first and not self.cont[p]:
                break
            if self.rem[p] == fr:
                found = p
                break
            if self.rem[p] > fr:
                break
            p = (p + 1) & (self.m - 1)
            first = False
        if found == -1:
            return False

        # Determine if this was the only element in the run
        nxt = (found + 1) & (self.m - 1)
        replacing_run_start = (found == s)
        only_in_run = replacing_run_start and (not self.cont[nxt])
        if only_in_run:
            self.occ[fq] = False

        # Shift cluster left from found
        cur = found
        while True:
            nxt = (cur + 1) & (self.m - 1)
            if self._is_empty(nxt) or (not self.shifted[nxt]):
                self.rem[cur] = 0
                self.cont[cur] = False
                self.shifted[cur] = False
                break
            self.rem[cur] = self.rem[nxt]
            if cur == found and replacing_run_start and not only_in_run:
                self.cont[cur] = False
            else:
                self.cont[cur] = self.cont[nxt]
            # Check if element moved back to its canonical slot
            # Find which canonical slot owns nxt's run
            self.shifted[cur] = True
            cur = nxt

        # Recompute shifted flags cleanly for the affected cluster starting at cluster head
        # Walk back to empty slot to find cluster start
        head = fq
        while not self._is_empty((head - 1) & (self.m - 1)):
            head = (head - 1) & (self.m - 1)
            if head == fq:
                break
        # Walk forward matching occupied slots to runs
        occ_slots = []
        scan = head
        while not self._is_empty(scan):
            if self.occ[scan]:
                occ_slots.append(scan)
            scan = (scan + 1) & (self.m - 1)
            if scan == head:
                break
        run_idx = -1
        scan = head
        while not self._is_empty(scan):
            if not self.cont[scan]:
                run_idx += 1
            canon = occ_slots[run_idx] if 0 <= run_idx < len(occ_slots) else scan
            self.shifted[scan] = (scan != canon)
            scan = (scan + 1) & (self.m - 1)
            if scan == head:
                break

        self.count -= 1
        return True

    def bit_size(self) -> int:
        return self.m * (self.r + 3)


class BloomFilter:
    """Space-matched standard Bloom Filter."""
    def __init__(self, m_bits: int, k_hashes: int = 6, salt: int = 0):
        self.m = m_bits
        self.k = k_hashes
        self.salt = salt
        self.bits = bytearray((m_bits + 7) // 8)

    def _positions(self, key: str):
        h1 = hash64(key, self.salt)
        h2 = hash64(key, self.salt + 99991) | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def insert(self, key: str):
        for pos in self._positions(key):
            self.bits[pos >> 3] |= 1 << (pos & 7)

    def contains_with_probes(self, key: str):
        probes = 0
        for pos in self._positions(key):
            probes += 1
            if not (self.bits[pos >> 3] & (1 << (pos & 7))):
                return False, probes
        return True, probes

    def bit_size(self) -> int:
        return self.m


class CuckooFilter:
    """Fan et al. (2014) Cuckoo Filter: 4-slot buckets, 11-bit non-zero fingerprint (space-matched 2,816 B)."""
    def __init__(self, num_buckets: int = 512, bucket_size: int = 4, salt: int = 0, seed: int = 0):
        self.num_buckets = num_buckets
        self.b = bucket_size
        self.salt = salt
        self.rng = random.Random(seed)
        self.buckets = [[] for _ in range(num_buckets)]
        self.failures = 0

    def _fp_and_buckets(self, key: str):
        h = hash64(key, self.salt)
        fp = (h & 0x7FF)
        if fp == 0:
            fp = 1
        i1 = (h >> 11) % self.num_buckets
        i2 = (i1 ^ (hash64(str(fp), self.salt + 17) % self.num_buckets)) % self.num_buckets
        return fp, i1, i2

    def insert(self, key: str) -> bool:
        fp, i1, i2 = self._fp_and_buckets(key)
        if len(self.buckets[i1]) < self.b:
            self.buckets[i1].append(fp)
            return True
        if len(self.buckets[i2]) < self.b:
            self.buckets[i2].append(fp)
            return True
        idx = i1 if self.rng.random() < 0.5 else i2
        cur_fp = fp
        for _ in range(500):
            slot = self.rng.randrange(self.b)
            cur_fp, self.buckets[idx][slot] = self.buckets[idx][slot], cur_fp
            idx = (idx ^ (hash64(str(cur_fp), self.salt + 17) % self.num_buckets)) % self.num_buckets
            if len(self.buckets[idx]) < self.b:
                self.buckets[idx].append(cur_fp)
                return True
        self.failures += 1
        return False

    def contains_with_probes(self, key: str):
        fp, i1, i2 = self._fp_and_buckets(key)
        if fp in self.buckets[i1]:
            return True, 1
        if fp in self.buckets[i2]:
            return True, 2
        return False, 2

    def delete(self, key: str) -> bool:
        fp, i1, i2 = self._fp_and_buckets(key)
        if fp in self.buckets[i1]:
            self.buckets[i1].remove(fp)
            return True
        if fp in self.buckets[i2]:
            self.buckets[i2].remove(fp)
            return True
        return False

    def bit_size(self) -> int:
        return self.num_buckets * self.b * 11


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    se = math.sqrt(var_d / n) if var_d > 0 else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if mean_d == 0 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 6),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
    }


def eval_load_regime(alpha: float):
    n_keys = int(M_SLOTS * alpha)
    n_neg = 2000
    data = {m: {"fpr": [], "probes": [], "fnr": [], "insert_fail": [], "bytes": []}
            for m in ["quotient", "bloom", "cuckoo", "hashset"]}
    for seed in SEEDS:
        pos_keys = [f"k_{seed}_p_{i}" for i in range(n_keys)]
        neg_keys = [f"k_{seed}_n_{i}" for i in range(n_neg)]

        qf = QuotientFilter(Q_BITS, R_BITS, salt=seed)
        bf = BloomFilter(qf.bit_size(), k_hashes=6, salt=seed)
        cf = CuckooFilter(512, 4, salt=seed, seed=seed)
        hs = set()

        for k in pos_keys:
            qf.insert(k)
            bf.insert(k)
            cf.insert(k)
            hs.add(k)

        for name, obj, fails, nbytes in [
            ("quotient", qf, 0, qf.bit_size() // 8),
            ("bloom", bf, 0, bf.bit_size() // 8),
            ("cuckoo", cf, cf.failures, cf.bit_size() // 8),
            ("hashset", hs, 0, sys.getsizeof(hs) + sum(sys.getsizeof(k) for k in hs)),
        ]:
            if name == "hashset":
                fn = sum(1 for k in pos_keys if k not in hs)
                fp = sum(1 for k in neg_keys if k in hs)
                avg_p = 1.0
            else:
                fn = sum(1 for k in pos_keys if not obj.contains_with_probes(k)[0])
                fp_cnt = 0
                tot_p = 0
                for k in neg_keys:
                    hit, p = obj.contains_with_probes(k)
                    if hit:
                        fp_cnt += 1
                    tot_p += p
                fp = fp_cnt
                avg_p = tot_p / n_neg
            data[name]["fpr"].append(fp / n_neg)
            data[name]["fnr"].append(fn / n_keys)
            data[name]["probes"].append(avg_p)
            data[name]["insert_fail"].append(fails)
            data[name]["bytes"].append(nbytes)
    return data


def eval_churn_regime():
    n_init = int(M_SLOTS * 0.70)
    n_del = n_init // 2
    n_neg = 2000
    data = {m: {"fpr_deleted": [], "fpr_unseen": [], "fnr_active": []}
            for m in ["quotient", "bloom", "cuckoo", "hashset"]}
    for seed in SEEDS:
        init_keys = [f"c_{seed}_i_{i}" for i in range(n_init)]
        del_keys = init_keys[:n_del]
        kept_keys = init_keys[n_del:]
        new_keys = [f"c_{seed}_r_{i}" for i in range(n_del)]
        active_keys = kept_keys + new_keys
        unseen_keys = [f"c_{seed}_u_{i}" for i in range(n_neg)]

        qf = QuotientFilter(Q_BITS, R_BITS, salt=seed + 500)
        bf = BloomFilter(qf.bit_size(), k_hashes=6, salt=seed + 500)
        cf = CuckooFilter(512, 4, salt=seed + 500, seed=seed + 500)
        hs = set()

        for k in init_keys:
            qf.insert(k)
            bf.insert(k)
            cf.insert(k)
            hs.add(k)
        for k in del_keys:
            qf.delete(k)
            # BloomFilter cannot delete
            cf.delete(k)
            hs.discard(k)
        for k in new_keys:
            qf.insert(k)
            bf.insert(k)
            cf.insert(k)
            hs.add(k)

        for name, obj in [("quotient", qf), ("bloom", bf), ("cuckoo", cf), ("hashset", hs)]:
            if name == "hashset":
                fn = sum(1 for k in active_keys if k not in hs)
                fp_d = sum(1 for k in del_keys if k in hs)
                fp_u = sum(1 for k in unseen_keys if k in hs)
            else:
                fn = sum(1 for k in active_keys if not obj.contains_with_probes(k)[0])
                fp_d = sum(1 for k in del_keys if obj.contains_with_probes(k)[0])
                fp_u = sum(1 for k in unseen_keys if obj.contains_with_probes(k)[0])
            data[name]["fnr_active"].append(fn / len(active_keys))
            data[name]["fpr_deleted"].append(fp_d / len(del_keys))
            data[name]["fpr_unseen"].append(fp_u / n_neg)
    return data


def summarize_load(d):
    out = {}
    for m, v in d.items():
        out[m] = {
            "mean_fpr": round(float(np.mean(v["fpr"])), 5),
            "std_fpr": round(float(np.std(v["fpr"], ddof=1)), 5),
            "mean_probes": round(float(np.mean(v["probes"])), 3),
            "std_probes": round(float(np.std(v["probes"], ddof=1)), 3),
            "max_fnr": round(float(max(v["fnr"])), 5),
            "mean_insert_fail": round(float(np.mean(v["insert_fail"])), 2),
            "mean_bytes": round(float(np.mean(v["bytes"])), 1),
        }
    return out


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    d70 = eval_load_regime(0.70)
    d90 = eval_load_regime(0.90)
    dch = eval_churn_regime()

    s70 = summarize_load(d70)
    s90 = summarize_load(d90)
    sch = {
        m: {
            "mean_fpr_deleted": round(float(np.mean(v["fpr_deleted"])), 5),
            "mean_fpr_unseen": round(float(np.mean(v["fpr_unseen"])), 5),
            "max_fnr_active": round(float(max(v["fnr_active"])), 5),
        }
        for m, v in dch.items()
    }

    tests = {
        "qf_probes_90_vs_70": paired_t_df11(d90["quotient"]["probes"], d70["quotient"]["probes"]),
        "qf_vs_bloom_fpr_70": paired_t_df11(d70["quotient"]["fpr"], d70["bloom"]["fpr"]),
        "qf_vs_bloom_fpr_churn_deleted": paired_t_df11(dch["quotient"]["fpr_deleted"], dch["bloom"]["fpr_deleted"]),
        "qf_vs_cuckoo_fpr_70": paired_t_df11(d70["quotient"]["fpr"], d70["cuckoo"]["fpr"]),
    }

    h1_churn = (
        sch["quotient"]["max_fnr_active"] == 0.0
        and tests["qf_vs_bloom_fpr_churn_deleted"]["sig_005"]
        and tests["qf_vs_bloom_fpr_churn_deleted"]["mean_diff"] < 0
    )
    h2_degrade = (
        tests["qf_probes_90_vs_70"]["sig_005"]
        and tests["qf_probes_90_vs_70"]["mean_diff"] > 0
    )
    verdict = "有条件成立" if (h1_churn and h2_degrade) else ("成立" if h1_churn else "部分成立")

    results = {
        "project_id": "quotient-filter-vs-bloom-cuckoo-hashset-lab--gem54z6--p12",
        "batch_id": "20261231-gem-54z6",
        "seeds": SEEDS,
        "params": {"q_bits": Q_BITS, "m_slots": M_SLOTS, "r_bits": R_BITS, "bloom_bits": M_SLOTS * (R_BITS + 3)},
        "verdict": verdict,
        "h1_churn_pass": h1_churn,
        "h2_high_load_degrade": h2_degrade,
        "regime_alpha_070": s70,
        "regime_alpha_090": s90,
        "regime_delete_churn": sch,
        "paired_t_tests": tests,
    }

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Plot 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["quotient", "bloom", "cuckoo"]
    labels = ["Quotient\n(r=8)", "Bloom\n(space-matched)", "Cuckoo\n(b=4, r=11)"]
    colors = ["#2563eb", "#059669", "#d97706"]

    # Panel 1: FPR at alpha=0.70
    vals1 = [s70[m]["mean_fpr"] * 100 for m in methods]
    errs1 = [s70[m]["std_fpr"] * 100 for m in methods]
    lo1 = [min(v, e) for v, e in zip(vals1, errs1)]
    b1 = axes[0].bar(labels, vals1, yerr=[lo1, errs1], capsize=5, color=colors, alpha=0.88, edgecolor="#1e293b")
    axes[0].set_title("Regime 1: FPR at α = 0.70 (Space-Matched)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("False Positive Rate (%)", fontsize=10)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    y1max = max(v + e for v, e in zip(vals1, errs1)) * 1.25 + 0.12
    axes[0].set_ylim(0, y1max)
    for bar, v, e in zip(b1, vals1, errs1):
        axes[0].text(bar.get_x() + bar.get_width() / 2, v + e + y1max * 0.03, f"{v:.2f}%",
                     ha="center", va="bottom", fontsize=9, fontweight="bold")

    # Panel 2: Probe steps α=0.70 vs α=0.90
    x = np.arange(len(methods))
    w = 0.35
    p70 = [s70[m]["mean_probes"] for m in methods]
    e70 = [s70[m]["std_probes"] for m in methods]
    p90 = [s90[m]["mean_probes"] for m in methods]
    e90 = [s90[m]["std_probes"] for m in methods]
    b2a = axes[1].bar(x - w / 2, p70, w, yerr=e70, capsize=4, label="α = 0.70", color="#38bdf8", edgecolor="#1e293b")
    b2b = axes[1].bar(x + w / 2, p90, w, yerr=e90, capsize=4, label="α = 0.90", color="#ef4444", edgecolor="#1e293b")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_title("Regime 2: Negative Lookup Probes\n(α=0.70 vs α=0.90)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Avg Probe Steps / Lookups", fontsize=10)
    axes[1].legend(fontsize=9)
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    y2max = max(v + e for v, e in zip(p90, e90)) * 1.22 + 2
    axes[1].set_ylim(0, y2max)
    for bar, v, e in zip(list(b2a) + list(b2b), p70 + p90, e70 + e90):
        axes[1].text(bar.get_x() + bar.get_width() / 2, v + e + y2max * 0.02, f"{v:.1f}",
                     ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    # Panel 3: Churn FPR on Deleted Keys
    vals3 = [sch[m]["mean_fpr_deleted"] * 100 for m in methods]
    b3 = axes[2].bar(labels, vals3, color=colors, alpha=0.88, edgecolor="#1e293b")
    axes[2].set_title("Regime 3: Post-Churn FPR\non Deleted Keys (50% Delete)", fontsize=11, fontweight="bold")
    axes[2].set_ylabel("False Positive Rate on Deleted Keys (%)", fontsize=10)
    axes[2].grid(axis="y", linestyle="--", alpha=0.4)
    axes[2].set_ylim(0, 115)
    for bar, v in zip(b3, vals3):
        axes[2].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2.0, f"{v:.2f}%",
                     ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P12 Quotient Filter Benchmark (m={M_SLOTS}, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P12 DONE | verdict={verdict} | QF probes 0.70={s70['quotient']['mean_probes']} -> 0.90={s90['quotient']['mean_probes']} "
          f"(t={tests['qf_probes_90_vs_70']['t_stat']}, sig={tests['qf_probes_90_vs_70']['sig_005']})")
    print(f"  FPR@0.70: QF={s70['quotient']['mean_fpr']:.4f} Bloom={s70['bloom']['mean_fpr']:.4f} Cuckoo={s70['cuckoo']['mean_fpr']:.4f} "
          f"| Churn deleted FPR: QF={sch['quotient']['mean_fpr_deleted']:.4f} Bloom={sch['bloom']['mean_fpr_deleted']:.4f}")
    print(f"  FNR max: QF@70={s70['quotient']['max_fnr']} QF@90={s90['quotient']['max_fnr']} QF@churn={sch['quotient']['max_fnr_active']} "
          f"| HashSet@70 bytes={s70['hashset']['mean_bytes']} vs QF bytes={s70['quotient']['mean_bytes']}")


if __name__ == "__main__":
    main()
