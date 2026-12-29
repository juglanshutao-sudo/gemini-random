#!/usr/bin/env python3
"""P15 v3 Multi-seed benchmark with in-range Bloom negative lookups and mixed deletes."""
import json
import os
import random
import shutil
import tempfile
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lsm_kv import LSMKVStore


def zipf_keys(n_ops: int, keyspace: int, alpha: float, seed: int):
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, keyspace + 1, dtype=np.float64)
    probs = 1.0 / (ranks ** alpha)
    probs /= probs.sum()
    return rng.choice(keyspace, size=n_ops, p=probs)


def run_experiment(strategy: str, workload: str, n_writes: int = 8000, n_reads: int = 1500,
                   keyspace: int = 2000, val_size: int = 128, delete_ratio: float = 0.08, seed: int = 42):
    td = tempfile.mkdtemp(prefix=f"lsm_{strategy}_{workload}_")
    try:
        db = LSMKVStore(td, memtable_limit_bytes=20 * 1024, compaction_strategy=strategy, level0_trigger=4)
        rng = random.Random(seed)
        # Use EVEN key IDs for live keys so ODD key IDs fall strictly inside [min_key, max_key] for true Bloom filter negative tests!
        if workload == "uniform":
            w_keys = [rng.randrange(keyspace) * 2 for _ in range(n_writes)]
            r_keys = [rng.randrange(keyspace) * 2 for _ in range(n_reads)]
        else:
            w_keys = (zipf_keys(n_writes, keyspace, alpha=1.1, seed=seed) * 2).tolist()
            r_keys = (zipf_keys(n_reads, keyspace, alpha=1.1, seed=seed + 1) * 2).tolist()

        payload_pool = [os.urandom(val_size) for _ in range(32)]
        live_keys = {}
        t0 = time.perf_counter()
        for i, kid in enumerate(w_keys):
            k = f"user:{kid:06d}".encode()
            if rng.random() < delete_ratio and k in live_keys:
                db.delete(k)
                live_keys.pop(k, None)
            else:
                v = payload_pool[i & 31]
                db.put(k, v)
                live_keys[k] = v
        db.flush()
        write_sec = time.perf_counter() - t0

        logical_live_bytes = sum(len(k) + len(v) for k, v in live_keys.items())
        disk_usage = db.disk_usage_bytes()
        sa = disk_usage / max(1, logical_live_bytes)

        latencies_us = []
        for kid in r_keys:
            k = f"user:{kid:06d}".encode()
            rt0 = time.perf_counter()
            got = db.get(k)
            latencies_us.append((time.perf_counter() - rt0) * 1e6)
            assert got == live_keys.get(k), f"Consistency error for {k!r}"

        # True in-range negative lookups (odd IDs inside [0, 2*keyspace])
        skips_before = db.bloom_skips
        probes_before = db.sst_probes
        neg_lat_us = []
        for i in range(500):
            k = f"user:{(rng.randrange(keyspace) * 2 + 1):06d}".encode()
            rt0 = time.perf_counter()
            got = db.get(k)
            neg_lat_us.append((time.perf_counter() - rt0) * 1e6)
            assert got is None
        neg_bloom_skips = db.bloom_skips - skips_before
        neg_sst_probes = db.sst_probes - probes_before

        st = db.stats()
        db.close()
        return {
            "strategy": strategy,
            "workload": workload,
            "seed": seed,
            "write_throughput_ops_s": round(n_writes / write_sec, 1),
            "write_amplification": st["write_amplification"],
            "space_amplification": round(sa, 3),
            "compaction_count": st["compaction_count"],
            "read_p50_us": round(float(np.percentile(latencies_us, 50)), 2),
            "read_p99_us": round(float(np.percentile(latencies_us, 99)), 2),
            "neg_read_p95_us": round(float(np.percentile(neg_lat_us, 95)), 2),
            "neg_bloom_skips": neg_bloom_skips,
            "neg_sst_probes": neg_sst_probes,
            "levels": st["levels"],
        }
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidence")
    os.makedirs(out_dir, exist_ok=True)
    seeds = [42, 99, 137]
    raw = []
    agg = []
    for wl in ("uniform", "zipf"):
        for strat in ("leveled", "tiered"):
            runs = [run_experiment(strat, wl, seed=s) for s in seeds]
            raw.extend(runs)
            agg.append({
                "workload": wl,
                "strategy": strat,
                "seeds": seeds,
                "wa_mean": round(float(np.mean([r["write_amplification"] for r in runs])), 3),
                "wa_std": round(float(np.std([r["write_amplification"] for r in runs])), 3),
                "sa_mean": round(float(np.mean([r["space_amplification"] for r in runs])), 3),
                "sa_std": round(float(np.std([r["space_amplification"] for r in runs])), 3),
                "p99_mean_us": round(float(np.mean([r["read_p99_us"] for r in runs])), 2),
                "neg_bloom_skips_mean": round(float(np.mean([r["neg_bloom_skips"] for r in runs])), 1),
                "neg_sst_probes_mean": round(float(np.mean([r["neg_sst_probes"] for r in runs])), 1),
            })

    with open(os.path.join(out_dir, "benchmark_results_v3.json"), "w", encoding="utf-8") as f:
        json.dump({"aggregated": agg, "runs": raw}, f, indent=2)

    labels = [f"{r['workload']}\n{r['strategy']}" for r in agg]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), facecolor="#0f172a")
    colors = ["#38bdf8", "#f59e0b", "#38bdf8", "#f59e0b"]
    for ax, vals, errs, title, ylabel in [
        (axes[0], [r["wa_mean"] for r in agg], [r["wa_std"] for r in agg], "Write Amplification (3-seed mean)", "Disk / Logical Bytes"),
        (axes[1], [r["sa_mean"] for r in agg], [r["sa_std"] for r in agg], "Space Amplification (3-seed mean)", "Disk / Live Logical Bytes"),
        (axes[2], [r["p99_mean_us"] for r in agg], None, "Point Read p99 Latency (3-seed mean)", "Microseconds (us)"),
    ]:
        ax.set_facecolor("#1e293b")
        bars = ax.bar(labels, vals, yerr=errs, capsize=4, color=colors, ecolor="#e2e8f0")
        ax.set_title(title, color="#f8fafc", fontsize=10.5, pad=8)
        ax.set_ylabel(ylabel, color="#cbd5e1", fontsize=9)
        ax.tick_params(colors="#cbd5e1", labelsize=8.5)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}", ha="center", va="bottom", color="#f8fafc", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "compaction_comparison_v3.png"), dpi=140, facecolor="#0f172a")
    plt.close()
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
