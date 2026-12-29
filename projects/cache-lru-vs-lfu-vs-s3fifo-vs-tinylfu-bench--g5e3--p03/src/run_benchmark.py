"""Benchmark LRU vs LFU vs W-TinyLFU vs S3-FIFO across 3 realistic cache traces."""
from __future__ import annotations
import csv
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cache_policies import LRUCache, LFUCache, WTinyLFUCache, S3FIFOCache

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def make_trace(kind: str, n: int = 30000, keyspace: int = 2000, seed: int = 42):
    rng = np.random.default_rng(seed)
    if kind == "zipf_web":
        raw = rng.zipf(1.05, size=n)
        return [int((x - 1) % keyspace) for x in raw]
    if kind == "scan_heavy":
        trace = []
        scan_id = keyspace + 1
        i = 0
        while len(trace) < n:
            if i % 500 == 250:
                # 150-key sequential scan burst
                for _ in range(150):
                    if len(trace) < n:
                        trace.append(scan_id)
                        scan_id += 1
            else:
                trace.append(int((rng.zipf(1.1) - 1) % keyspace))
            i += 1
        return trace
    # shifting_working_set
    trace = []
    phase_len = n // 3
    for p in range(3):
        offset = p * 600
        raw = rng.zipf(1.15, size=phase_len)
        trace.extend(int((offset + (x - 1)) % keyspace) for x in raw)
    return trace


def run():
    traces = {
        "zipf_web": make_trace("zipf_web"),
        "scan_heavy": make_trace("scan_heavy"),
        "shifting_ws": make_trace("shifting_ws"),
    }
    keyspace = 2000
    ratios = [0.02, 0.05, 0.10, 0.20]
    policies = [("LRU", LRUCache), ("LFU", LFUCache), ("W-TinyLFU", WTinyLFUCache), ("S3-FIFO", S3FIFOCache)]

    rows = []
    for tname, trace in traces.items():
        for r in ratios:
            cap = int(keyspace * r)
            for pname, cls in policies:
                cache = cls(cap)
                hits = sum(1 for k in trace if cache.access(k))
                hr = hits / len(trace)
                rows.append({
                    "trace": tname,
                    "cap_ratio": r,
                    "capacity": cap,
                    "policy": pname,
                    "hit_rate_pct": round(hr * 100.0, 2),
                })

    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "metrics.json").write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=150)
    colors = {"LRU": "#64748b", "LFU": "#ea580c", "W-TinyLFU": "#2563eb", "S3-FIFO": "#16a34a"}
    markers = {"LRU": "o", "LFU": "v", "W-TinyLFU": "s", "S3-FIFO": "^"}
    titles = {"zipf_web": "Zipf(1.05) Web Cache", "scan_heavy": "Scan-Heavy (Zipf + One-Hit Scans)", "shifting_ws": "Shifting Working Set (3 Phases)"}
    xs = [int(r * 100) for r in ratios]

    for ax, tname in zip(axes, ["zipf_web", "scan_heavy", "shifting_ws"]):
        for pname, _ in policies:
            ys = [row["hit_rate_pct"] for row in rows if row["trace"] == tname and row["policy"] == pname]
            ax.plot(xs, ys, marker=markers[pname], lw=2, color=colors[pname], label=pname)
        ax.set_title(titles[tname])
        ax.set_xlabel("Cache Size (% of Keyspace)")
        ax.set_ylabel("Hit Rate (%)")
        ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("Cache Eviction Policy Benchmark: LRU vs LFU vs W-TinyLFU vs S3-FIFO (N=30,000)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT / "cache_policy_bench.png")
    plt.close(fig)
    print("P03 benchmark complete.")


if __name__ == "__main__":
    run()
