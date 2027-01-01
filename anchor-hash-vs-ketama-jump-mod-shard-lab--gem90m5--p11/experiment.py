#!/usr/bin/env python3
"""
Exploratory Lab P11 (gem90m5):
AnchorHash vs Ketama Ring vs Jump Consistent Hash vs Modulo Sharding
under arbitrary non-tail node removals (12 seeds, paired t-test df=11).
"""
import bisect
import hashlib
import json
import math
import os
import random
import statistics
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201
N_INIT = 64
ANCHOR_CAP = 96
N_REMOVE = 8
N_KEYS = 8000


def h64(key_bytes, salt=0):
    d = hashlib.blake2b(key_bytes + salt.to_bytes(4, "little"), digest_size=8).digest()
    return int.from_bytes(d, "little")


def jump_hash(key_u64, num_buckets):
    if num_buckets <= 0:
        raise ValueError("num_buckets must be >= 1")
    b, j = -1, 0
    k = key_u64
    while j < num_buckets:
        b = j
        k = (k * 2862933555777941757 + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (float(1 << 31) / float((k >> 33) + 1)))
    return b


class AnchorHash:
    """Mendelson et al. (2021) AnchorHash with O(1) working-set removal/addition."""
    def __init__(self, anchor_cap, working_count):
        self.a = anchor_cap
        self.A = [0] * anchor_cap
        self.K = list(range(anchor_cap))
        self.L = list(range(anchor_cap))
        self.W = list(range(anchor_cap))
        self.N = anchor_cap
        self.R = []
        for b in range(anchor_cap - 1, working_count - 1, -1):
            self.remove_bucket(b)

    def remove_bucket(self, b):
        if self.N <= 1:
            raise ValueError("Cannot remove last active bucket")
        self.N -= 1
        self.A[b] = self.N
        self.R.append(b)
        self.W[self.L[b]] = self.W[self.N]
        self.L[self.W[self.N]] = self.L[b]
        self.K[b] = self.W[self.N]

    def add_bucket(self):
        if not self.R:
            raise ValueError("AnchorHash at full capacity")
        b = self.R.pop()
        self.A[b] = 0
        self.L[b] = self.N
        self.W[self.N] = b
        self.K[b] = b
        self.N += 1
        return b

    def get_bucket(self, key_bytes):
        # Faithful Mendelson et al. (2021): use removed bucket ID b as hash salt
        b = h64(key_bytes, 0) % self.a
        while self.A[b] > 0:
            h = h64(key_bytes, b + 1) % self.A[b]
            while self.A[h] >= self.A[b]:
                h = self.K[h]
            b = h
        return b


class KetamaRing:
    def __init__(self, nodes, vnodes=160):
        self.vnodes = vnodes
        self.ring = []
        self.owners = []
        self.nodes = set(nodes)
        self._rebuild()

    def _rebuild(self):
        pairs = []
        for n in sorted(self.nodes):
            nb = f"node-{n}".encode()
            for v in range(self.vnodes):
                pairs.append((h64(nb, v), n))
        pairs.sort(key=lambda x: x[0])
        self.ring = [p[0] for p in pairs]
        self.owners = [p[1] for p in pairs]

    def remove(self, b):
        self.nodes.remove(b)
        self._rebuild()

    def get_bucket(self, key_bytes):
        if not self.ring:
            raise ValueError("KetamaRing has no active nodes")
        hv = h64(key_bytes, 0)
        idx = bisect.bisect_left(self.ring, hv)
        if idx == len(self.ring):
            idx = 0
        return self.owners[idx]


def paired_t_df11(xs, ys):
    ds = [x - y for x, y in zip(xs, ys)]
    mean_d = statistics.mean(ds)
    var_d = statistics.variance(ds)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_stat = mean_d / math.sqrt(var_d / len(ds))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "note": "paired_t"}


def load_cv(assignments, active_nodes):
    counts = {n: 0 for n in active_nodes}
    for a in assignments:
        counts[a] += 1
    vals = list(counts.values())
    return statistics.stdev(vals) / statistics.mean(vals)


def run_experiment():
    algos = ["AnchorHash", "Ketama(160)", "Jump(Reindex)", "Modulo(Reindex)"]
    move_rates = {k: [] for k in algos}
    cvs = {k: [] for k in algos}
    lat_us = {k: [] for k in algos}

    for seed in SEEDS:
        rng = random.Random(seed)
        keys = [f"k-{seed}-{i}".encode() for i in range(N_KEYS)]
        key_u64 = [h64(k, 999) for k in keys]
        removed = rng.sample(range(N_INIT), N_REMOVE)
        active_after = [n for n in range(N_INIT) if n not in set(removed)]

        def bench_us(fn):
            fn()  # warmup
            ts = []
            for _ in range(3):
                t0 = time.perf_counter()
                res = fn()
                ts.append((time.perf_counter() - t0) * 1e6 / N_KEYS)
            return res, statistics.median(ts)

        # 1. AnchorHash (also sanity-check add_bucket round-trip on first seed)
        ah = AnchorHash(ANCHOR_CAP, N_INIT)
        if seed == SEEDS[0]:
            added = ah.add_bucket()
            assert ah.N == N_INIT + 1
            ah.remove_bucket(added)
            assert ah.N == N_INIT
        b_before = [ah.get_bucket(k) for k in keys]
        assert set(b_before).issubset(set(range(N_INIT)))
        for r in removed:
            ah.remove_bucket(r)
        b_after, us = bench_us(lambda: [ah.get_bucket(k) for k in keys])
        lat_us["AnchorHash"].append(us)
        assert set(b_after).issubset(set(active_after))
        move_rates["AnchorHash"].append(sum(1 for a, b in zip(b_before, b_after) if a != b) / N_KEYS)
        cvs["AnchorHash"].append(load_cv(b_after, active_after))

        # 2. Ketama
        kt = KetamaRing(range(N_INIT), vnodes=160)
        b_before = [kt.get_bucket(k) for k in keys]
        for r in removed:
            kt.remove(r)
        b_after, us = bench_us(lambda: [kt.get_bucket(k) for k in keys])
        lat_us["Ketama(160)"].append(us)
        move_rates["Ketama(160)"].append(sum(1 for a, b in zip(b_before, b_after) if a != b) / N_KEYS)
        cvs["Ketama(160)"].append(load_cv(b_after, active_after))

        # 3. Jump Consistent Hash (symmetric hashing included in timing; reindexed active array)
        b_before = [jump_hash(h64(k, 999), N_INIT) for k in keys]
        n_act = len(active_after)
        b_after, us = bench_us(lambda: [active_after[jump_hash(h64(k, 999), n_act)] for k in keys])
        lat_us["Jump(Reindex)"].append(us)
        move_rates["Jump(Reindex)"].append(sum(1 for a, b in zip(b_before, b_after) if a != b) / N_KEYS)
        cvs["Jump(Reindex)"].append(load_cv(b_after, active_after))

        # 4. Modulo Hash (symmetric hashing included in timing)
        b_before = [h64(k, 999) % N_INIT for k in keys]
        b_after, us = bench_us(lambda: [active_after[h64(k, 999) % n_act] for k in keys])
        lat_us["Modulo(Reindex)"].append(us)
        move_rates["Modulo(Reindex)"].append(sum(1 for a, b in zip(b_before, b_after) if a != b) / N_KEYS)
        cvs["Modulo(Reindex)"].append(load_cv(b_after, active_after))

    summary = {}
    for a in algos:
        summary[a] = {
            "move_rate_mean": statistics.mean(move_rates[a]),
            "move_rate_sd": statistics.stdev(move_rates[a]),
            "cv_mean": statistics.mean(cvs[a]),
            "cv_sd": statistics.stdev(cvs[a]),
            "lat_us_mean": statistics.mean(lat_us[a]),
            "lat_us_sd": statistics.stdev(lat_us[a]),
        }

    tests = {
        "move_anchor_vs_jump": paired_t_df11(move_rates["AnchorHash"], move_rates["Jump(Reindex)"]),
        "move_anchor_vs_mod": paired_t_df11(move_rates["AnchorHash"], move_rates["Modulo(Reindex)"]),
        "cv_anchor_vs_ketama": paired_t_df11(cvs["AnchorHash"], cvs["Ketama(160)"]),
        "lat_anchor_vs_ketama": paired_t_df11(lat_us["AnchorHash"], lat_us["Ketama(160)"]),
    }

    # Honest official verdict
    opt_move = N_REMOVE / N_INIT  # 0.125
    ah_near_opt = abs(summary["AnchorHash"]["move_rate_mean"] - opt_move) < 0.015
    beats_jump_move = tests["move_anchor_vs_jump"]["significant"] and tests["move_anchor_vs_jump"]["mean_diff"] < 0
    beats_ketama_cv = tests["cv_anchor_vs_ketama"]["significant"] and tests["cv_anchor_vs_ketama"]["mean_diff"] < 0
    faster_than_ketama = tests["lat_anchor_vs_ketama"]["significant"] and tests["lat_anchor_vs_ketama"]["mean_diff"] < 0

    if ah_near_opt and beats_jump_move and beats_ketama_cv and faster_than_ketama:
        verdict = "成立"
    elif ah_near_opt and beats_jump_move and beats_ketama_cv:
        verdict = "有条件成立"
    elif ah_near_opt or beats_ketama_cv:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P11_AnchorHash_vs_Baselines",
        "seeds": SEEDS,
        "config": {"n_init": N_INIT, "anchor_cap": ANCHOR_CAP, "n_remove": N_REMOVE, "n_keys": N_KEYS, "theoretical_opt_move": opt_move},
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    colors = ["#2563eb", "#0891b2", "#d97706", "#dc2626"]
    labels = ["AnchorHash", "Ketama\n(160 vn)", "Jump\n(Reindex)", "Modulo\n(Reindex)"]

    m_vals = [summary[a]["move_rate_mean"] * 100 for a in algos]
    m_errs = [summary[a]["move_rate_sd"] * 100 for a in algos]
    axes[0].bar(labels, m_vals, yerr=m_errs, capsize=4, color=colors, alpha=0.88)
    axes[0].axhline(opt_move * 100, color="#16a34a", linestyle="--", linewidth=1.3, label="Theoretical Opt (12.5%)")
    axes[0].set_title("Key Remapping on 8 Arbitrary Removals")
    axes[0].set_ylabel("Keys Moved (%)")
    axes[0].legend(fontsize=8, loc="upper left")
    axes[0].grid(axis="y", alpha=0.3)

    c_vals = [summary[a]["cv_mean"] for a in algos]
    c_errs = [summary[a]["cv_sd"] for a in algos]
    axes[1].bar(labels, c_vals, yerr=c_errs, capsize=4, color=colors, alpha=0.88)
    axes[1].set_title("Shard Load Imbalance (CV, lower better)")
    axes[1].set_ylabel("Coefficient of Variation")
    axes[1].grid(axis="y", alpha=0.3)

    l_vals = [summary[a]["lat_us_mean"] for a in algos]
    l_errs = [summary[a]["lat_us_sd"] for a in algos]
    axes[2].bar(labels, l_vals, yerr=l_errs, capsize=4, color=colors, alpha=0.88)
    axes[2].set_title("Lookup Latency (Python, lower better)")
    axes[2].set_ylabel("Latency (us / key)")
    axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P11: AnchorHash vs Consistent Hash Baselines (12 seeds, N=64->56) | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P11 DONE | Verdict={verdict}")
    for a in algos:
        s = summary[a]
        print(f"  {a:16s} move={s['move_rate_mean']*100:5.2f}%±{s['move_rate_sd']*100:4.2f}% | CV={s['cv_mean']:.4f} | lat={s['lat_us_mean']:.2f}us")


if __name__ == "__main__":
    run_experiment()
