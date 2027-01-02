"""V2 5-seed cache benchmark with constant Zipf(1.1), 20% warmup exclusion, LFU-DA, and Belady MIN."""
from __future__ import annotations
import csv
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cache_policies import LRUCache, LFUDACache, WTinyLFUCache, S3FIFOCache, belady_min_hits

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def make_trace(kind: str, n: int = 25000, keyspace: int = 2000, seed: int = 42):
    if kind not in ("zipf_web", "scan_heavy", "shifting_ws"):
        raise ValueError(f"unknown trace kind: {kind}")
    rng = np.random.default_rng(seed)
    if kind == "zipf_web":
        return [int((x - 1) % keyspace) for x in rng.zipf(1.1, size=n)]
    if kind == "scan_heavy":
        trace = []
        scan_id = keyspace + 1
        while len(trace) < n:
            if rng.random() < 0.0025:
                burst = int(rng.integers(80, 160))
                for _ in range(burst):
                    if len(trace) < n:
                        trace.append(scan_id)
                        scan_id += 1
            else:
                trace.append(int((rng.zipf(1.1) - 1) % keyspace))
        return trace
    trace = []
    phase_len = n // 3
    for p in range(3):
        offset = p * 600
        raw = rng.zipf(1.1, size=phase_len)
        trace.extend(int((offset + (x - 1)) % keyspace) for x in raw)
    return trace


def run():
    keyspace = 2000
    n_reqs = 25000
    warmup = 5000
    n_seeds = 5
    ratios = [0.02, 0.05, 0.10, 0.20]
    policies = [("LRU", LRUCache), ("LFU-DA", LFUDACache), ("W-TinyLFU", WTinyLFUCache), ("S3-FIFO", S3FIFOCache)]

    rows = []
    for tname in ("zipf_web", "scan_heavy", "shifting_ws"):
        traces = [make_trace(tname, n_reqs, keyspace, 42 + s) for s in range(n_seeds)]
        for r in ratios:
            cap = int(keyspace * r)
            # Belady OPT
            opt_hrs = [belady_min_hits(tr, cap, warmup) / (len(tr) - warmup) * 100.0 for tr in traces]
            rows.append({
                "trace": tname,
                "cap_ratio": r,
                "capacity": cap,
                "policy": "Belady-OPT",
                "hit_rate_mean_pct": round(float(np.mean(opt_hrs)), 2),
                "hit_rate_sd_pct": round(float(np.std(opt_hrs)), 2),
                "meta_bytes_per_slot": 0.0,
            })
            for pname, cls in policies:
                hrs = []
                meta_b = 0.0
                for tr in traces:
                    cache = cls(cap)
                    hits = 0
                    for idx, k in enumerate(tr):
                        h = cache.access(k)
                        if idx >= warmup and h:
                            hits += 1
                    hrs.append(hits / (len(tr) - warmup) * 100.0)
                    meta_b = cache.metadata_bytes() / cap
                rows.append({
                    "trace": tname,
                    "cap_ratio": r,
                    "capacity": cap,
                    "policy": pname,
                    "hit_rate_mean_pct": round(float(np.mean(hrs)), 2),
                    "hit_rate_sd_pct": round(float(np.std(hrs)), 2),
                    "meta_bytes_per_slot": round(meta_b, 1),
                })

    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "metrics.json").write_text(json.dumps({"n_reqs": n_reqs, "warmup": warmup, "n_seeds": n_seeds, "rows": rows}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    colors = {"Belady-OPT": "#0f172a", "LRU": "#64748b", "LFU-DA": "#ea580c", "W-TinyLFU": "#2563eb", "S3-FIFO": "#16a34a"}
    markers = {"Belady-OPT": "x", "LRU": "o", "LFU-DA": "v", "W-TinyLFU": "s", "S3-FIFO": "^"}
    titles = {"zipf_web": "Zipf(1.1) Web Cache", "scan_heavy": "Scan-Heavy (Zipf 1.1 + Random Scans)", "shifting_ws": "Shifting Working Set (Zipf 1.1)"}
    xs = [int(r * 100) for r in ratios]

    for ax, tname in zip(axes, ("zipf_web", "scan_heavy", "shifting_ws")):
        for pname in ("Belady-OPT", "LRU", "LFU-DA", "W-TinyLFU", "S3-FIFO"):
            ys = [row["hit_rate_mean_pct"] for row in rows if row["trace"] == tname and row["policy"] == pname]
            sds = [row["hit_rate_sd_pct"] for row in rows if row["trace"] == tname and row["policy"] == pname]
            ls = "--" if pname == "Belady-OPT" else "-"
            ax.errorbar(xs, ys, yerr=sds, marker=markers[pname], ls=ls, capsize=3, lw=1.9, color=colors[pname], label=pname)
        ax.set_title(titles[tname])
        ax.set_xlabel("Cache Size (% of Keyspace)")
        ax.set_ylabel("Steady-State Hit Rate (%)")
        ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("Cache Eviction V2: Constant Zipf(1.1), 20% Warmup, Aged LFU-DA & Belady OPT (5 Seeds)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT / "cache_policy_bench.png")
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    run()
