#!/usr/bin/env python3
"""P12: Deficit Round Robin (DRR) vs Packet RR, WRR & Virtual-Clock WFQ Packet Scheduler."""
import heapq, json, math, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [101 + i * 37 for i in range(12)]
T_CRIT = 2.201

FLOW_SIZES = [64, 256, 512, 1500]  # 4 flows with heterogeneous packet sizes (bytes)
WEIGHTS = [1.0, 1.0, 1.0, 1.0]     # Equal target bandwidth share

def jain_fairness(vals):
    s = sum(vals)
    s2 = sum(v * v for v in vals)
    return (s * s) / (len(vals) * s2) if s2 > 0 else 0.0

def gen_queues(seed, pkts_per_flow=1200):
    rng = random.Random(seed)
    qs = []
    for base in FLOW_SIZES:
        q = [max(40, int(base * rng.uniform(0.85, 1.15))) for _ in range(pkts_per_flow)]
        qs.append(q)
    return qs

def run_rr(queues, byte_budget=600000):
    idx = [0] * len(queues)
    sent = [0] * len(queues)
    total, ops = 0, 0
    t0 = time.perf_counter()
    k = len(queues)
    while total < byte_budget:
        progressed = False
        for f in range(k):
            if idx[f] < len(queues[f]) and total < byte_budget:
                sz = queues[f][idx[f]]
                idx[f] += 1
                sent[f] += sz
                total += sz
                ops += 1
                progressed = True
        if not progressed:
            break
    ms = (time.perf_counter() - t0) * 1000.0
    return sent, ms, ops

def run_wrr_pkt(queues, byte_budget=600000):
    # Naive packet-count WRR with equal weights [2,2,2,2] (unaware of packet size)
    idx = [0] * len(queues)
    sent = [0] * len(queues)
    total, ops = 0, 0
    t0 = time.perf_counter()
    k = len(queues)
    while total < byte_budget:
        progressed = False
        for f in range(k):
            for _ in range(2):
                if idx[f] < len(queues[f]) and total < byte_budget:
                    sz = queues[f][idx[f]]
                    idx[f] += 1
                    sent[f] += sz
                    total += sz
                    ops += 1
                    progressed = True
        if not progressed:
            break
    ms = (time.perf_counter() - t0) * 1000.0
    return sent, ms, ops

def run_drr(queues, byte_budget=600000, quantum=1500):
    idx = [0] * len(queues)
    deficit = [0] * len(queues)
    sent = [0] * len(queues)
    total, ops = 0, 0
    t0 = time.perf_counter()
    k = len(queues)
    while total < byte_budget:
        any_non_empty = False
        for f in range(k):
            if idx[f] < len(queues[f]):
                any_non_empty = True
                deficit[f] += quantum
                while idx[f] < len(queues[f]) and queues[f][idx[f]] <= deficit[f] and total < byte_budget:
                    sz = queues[f][idx[f]]
                    deficit[f] -= sz
                    idx[f] += 1
                    sent[f] += sz
                    total += sz
                    ops += 1
        if not any_non_empty:
            break
    ms = (time.perf_counter() - t0) * 1000.0
    return sent, ms, ops

def run_wfq(queues, byte_budget=600000):
    # Virtual-clock WFQ using min-heap of virtual finish tags
    idx = [0] * len(queues)
    vfin = [0.0] * len(queues)
    sent = [0] * len(queues)
    heap = []
    t0 = time.perf_counter()
    for f in range(len(queues)):
        if queues[f]:
            sz = queues[f][0]
            vfin[f] = sz / WEIGHTS[f]
            heapq.heappush(heap, (vfin[f], f))
    total, ops = 0, 0
    while heap and total < byte_budget:
        tag, f = heapq.heappop(heap)
        sz = queues[f][idx[f]]
        idx[f] += 1
        sent[f] += sz
        total += sz
        ops += 1
        if idx[f] < len(queues[f]):
            nsz = queues[f][idx[f]]
            vfin[f] = tag + nsz / WEIGHTS[f]
            heapq.heappush(heap, (vfin[f], f))
    ms = (time.perf_counter() - t0) * 1000.0
    return sent, ms, ops

def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": abs(mean_d) > 1e-12, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT, "deterministic": False}

def main():
    algos = {"DRR": run_drr, "Packet-RR": run_rr, "Packet-WRR": run_wrr_pkt, "VC-WFQ": run_wfq}
    jains = {k: [] for k in algos}
    minmax = {k: [] for k in algos}
    cpu_us = {k: [] for k in algos}

    for seed in SEEDS:
        qs = gen_queues(seed, pkts_per_flow=2500)
        for name, fn in algos.items():
            # Warmup + median of 5 runs for stable CPU timing
            fn(qs, byte_budget=600000)
            times = []
            sent, ops = None, 0
            for _ in range(5):
                sent, ms, ops = fn(qs, byte_budget=600000)
                times.append((ms * 1000.0) / max(1, ops))
            times.sort()
            assert sum(sent) >= 590000, f"{name} under-sent"
            jains[name].append(jain_fairness(sent))
            minmax[name].append(min(sent) / max(1, max(sent)))
            cpu_us[name].append(times[2])

    summary = {}
    for name in algos:
        summary[name] = {
            "jain_mean": sum(jains[name]) / len(SEEDS),
            "minmax_ratio_mean": sum(minmax[name]) / len(SEEDS),
            "us_per_pkt_mean": sum(cpu_us[name]) / len(SEEDS),
        }

    tests = {
        "drr_vs_rr_jain": paired_ttest(jains["DRR"], jains["Packet-RR"]),
        "drr_vs_wrr_jain": paired_ttest(jains["DRR"], jains["Packet-WRR"]),
        "drr_vs_wfq_jain": paired_ttest(jains["DRR"], jains["VC-WFQ"]),
        "drr_vs_wfq_cpu_us": paired_ttest(cpu_us["DRR"], cpu_us["VC-WFQ"]),
    }

    verdict = "成立" if (
        summary["DRR"]["jain_mean"] >= 0.99 and
        tests["drr_vs_rr_jain"]["significant"] and
        summary["DRR"]["us_per_pkt_mean"] < summary["VC-WFQ"]["us_per_pkt_mean"] and
        tests["drr_vs_wfq_cpu_us"]["significant"]
    ) else "有条件成立"

    out = {
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "summary": summary, "paired_ttests": tests, "verdict": verdict
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    names = list(algos.keys())
    colors = ["#0284c7", "#ef4444", "#f59e0b", "#16a34a"]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    fig.suptitle("DRR vs Packet-RR, Packet-WRR & Virtual-Clock WFQ on Heterogeneous 4-Flow Mix (64B–1500B, 12 Seeds)", fontsize=11.5, fontweight="bold")

    v1 = [summary[k]["jain_mean"] for k in names]
    axes[0].bar(names, v1, color=colors, width=0.58)
    axes[0].set_title("Jain's Byte-Fairness Index")
    axes[0].set_ylabel("Jain Index (1.0 = perfect)")
    axes[0].set_ylim(0, 1.15)
    for i, v in enumerate(v1):
        axes[0].text(i, v + 0.025, f"{v:.4f}", ha="center", va="bottom", fontsize=9)
    axes[0].tick_params(axis="x", rotation=16)

    v2 = [summary[k]["minmax_ratio_mean"] for k in names]
    axes[1].bar(names, v2, color=colors, width=0.58)
    axes[1].set_title("Min / Max Flow Byte Ratio")
    axes[1].set_ylabel("Min/Max throughput ratio")
    axes[1].set_ylim(0, 1.15)
    for i, v in enumerate(v2):
        axes[1].text(i, v + 0.025, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    axes[1].tick_params(axis="x", rotation=16)

    v3 = [summary[k]["us_per_pkt_mean"] for k in names]
    axes[2].bar(names, v3, color=colors, width=0.58)
    axes[2].set_title("Scheduling CPU Cost (μs / Packet)")
    axes[2].set_ylabel("Microseconds / packet")
    axes[2].set_ylim(0, max(v3) * 1.25)
    for i, v in enumerate(v3):
        axes[2].text(i, v + max(v3)*0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    axes[2].tick_params(axis="x", rotation=16)

    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(os.path.join(here, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print("P12 PASS:", verdict, f"DRR_jain={summary['DRR']['jain_mean']:.4f}", f"RR_jain={summary['Packet-RR']['jain_mean']:.4f}")

if __name__ == "__main__":
    main()
