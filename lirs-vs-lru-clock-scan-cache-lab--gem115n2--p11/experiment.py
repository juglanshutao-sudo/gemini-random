#!/usr/bin/env python3
"""P11 Exploratory Lab: LIRS vs LRU / CLOCK / FIFO under Scan-Mixed & Recency Workloads (12 seeds)."""
import json, math, random, statistics
from collections import OrderedDict, deque
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT = 2.201  # df=11, two-tailed alpha=0.05
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    t_val = mean_d / (sd_d / math.sqrt(n)) if sd_d > 1e-12 else (999.0 if mean_d > 1e-12 else -999.0 if mean_d < -1e-12 else 0.0)
    return mean_d, sd_d, t_val

def sim_lru(trace, cap):
    cache = OrderedDict()
    hits = 0
    for k in trace:
        if k in cache:
            hits += 1
            cache.move_to_end(k)
        else:
            if len(cache) >= cap:
                cache.popitem(last=False)
            cache[k] = True
    return hits / len(trace)

def sim_fifo(trace, cap):
    cache = set()
    q = deque()
    hits = 0
    for k in trace:
        if k in cache:
            hits += 1
        else:
            if len(cache) >= cap:
                old = q.popleft()
                cache.remove(old)
            cache.add(k)
            q.append(k)
    return hits / len(trace)

def sim_clock(trace, cap):
    slots = []
    ref = []
    pos = {}
    hand = 0
    hits = 0
    for k in trace:
        if k in pos:
            hits += 1
            ref[pos[k]] = 1
        else:
            if len(slots) < cap:
                pos[k] = len(slots)
                slots.append(k)
                ref.append(1)
            else:
                while ref[hand] == 1:
                    ref[hand] = 0
                    hand = (hand + 1) % cap
                old = slots[hand]
                del pos[old]
                slots[hand] = k
                ref[hand] = 1
                pos[k] = hand
                hand = (hand + 1) % cap
    return hits / len(trace)

def sim_lirs(trace, cap, hir_ratio=0.125):
    # Clean Jiang & Zhang (2002) LIRS implementation with strict resident capacity invariant
    lirs_hir = max(2, int(round(cap * hir_ratio)))
    lirs_lir = cap - lirs_hir
    S = OrderedDict()   # recency stack: key -> status ('LIR', 'HIR_RES', 'HIR_NONRES')
    Q = OrderedDict()   # resident HIR queue
    lir_cnt = 0
    hits = 0

    def prune_S():
        while S:
            k0, st0 = next(iter(S.items()))
            if st0 == "LIR":
                break
            S.popitem(last=False)

    for k in trace:
        st = S.get(k)
        if st == "LIR":
            hits += 1
            S.move_to_end(k)
            prune_S()
        elif st == "HIR_RES":
            hits += 1
            S.move_to_end(k)
            S[k] = "LIR"
            Q.pop(k, None)
            lir_cnt += 1
            if lir_cnt > lirs_lir:
                old_k, _ = S.popitem(last=False)
                lir_cnt -= 1
                if len(Q) >= lirs_hir:
                    evicted, _ = Q.popitem(last=False)
                    if evicted in S:
                        S[evicted] = "HIR_NONRES"
                Q[old_k] = True
                prune_S()
        elif k in Q:
            hits += 1
            Q.move_to_end(k)
            S[k] = "HIR_RES"
        else:
            if lir_cnt < lirs_lir:
                S[k] = "LIR"
                lir_cnt += 1
            else:
                if len(Q) >= lirs_hir:
                    evicted, _ = Q.popitem(last=False)
                    if evicted in S:
                        S[evicted] = "HIR_NONRES"
                if st == "HIR_NONRES":
                    S.move_to_end(k)
                    S[k] = "LIR"
                    lir_cnt += 1
                    old_k, _ = S.popitem(last=False)
                    lir_cnt -= 1
                    Q[old_k] = True
                    prune_S()
                else:
                    S[k] = "HIR_RES"
                    Q[k] = True
                    if len(S) > cap * 3:
                        for sk in list(S.keys()):
                            if S[sk] == "HIR_NONRES":
                                del S[sk]
                                if len(S) <= cap * 2:
                                    break
    return hits / len(trace)

def gen_scan_mixed(seed, n=4000, cap=64):
    rng = random.Random(seed)
    hot = list(range(48))  # fits in LIR (56)
    trace = []
    scan_id = 10000
    i = 0
    while len(trace) < n:
        if i % 260 == 180:
            for _ in range(96):
                trace.append(scan_id)
                scan_id += 1
        else:
            trace.append(rng.choice(hot))
        i += 1
    return trace[:n]

def gen_recency_shift(seed, n=4000, cap=64):
    rng = random.Random(seed)
    trace = []
    for phase in range(8):
        base = phase * 55
        ws = list(range(base, base + 58))
        for _ in range(n // 8):
            trace.append(rng.choice(ws))
    return trace

def main():
    seeds = list(range(101, 113))
    cap = 64
    res = {"scan_mixed": {m: [] for m in ["LIRS", "LRU", "CLOCK", "FIFO"]},
           "recency_shift": {m: [] for m in ["LIRS", "LRU", "CLOCK", "FIFO"]}}
    for s in seeds:
        t1 = gen_scan_mixed(s, 4000, cap)
        t2 = gen_recency_shift(s, 4000, cap)
        for name, tr in [("scan_mixed", t1), ("recency_shift", t2)]:
            res[name]["LIRS"].append(sim_lirs(tr, cap))
            res[name]["LRU"].append(sim_lru(tr, cap))
            res[name]["CLOCK"].append(sim_clock(tr, cap))
            res[name]["FIFO"].append(sim_fifo(tr, cap))

    summary = {}
    for wl in ("scan_mixed", "recency_shift"):
        summary[wl] = {m: {"mean": round(statistics.mean(v), 5), "sd": round(statistics.stdev(v), 5)} for m, v in res[wl].items()}
        summary[wl]["paired_vs_LIRS"] = {}
        for base in ("LRU", "CLOCK", "FIFO"):
            md, sd, tv = paired_t(res[wl]["LIRS"], res[wl][base])
            summary[wl]["paired_vs_LIRS"][base] = {"mean_diff": round(md, 5), "sd": round(sd, 5), "t_stat": round(tv, 3), "sig": abs(tv) > T_CRIT}

    scan_beats_all = all(summary["scan_mixed"]["paired_vs_LIRS"][b]["mean_diff"] >= 0.03 and summary["scan_mixed"]["paired_vs_LIRS"][b]["t_stat"] > T_CRIT for b in ("LRU", "CLOCK", "FIFO"))
    shift_beats_lru = summary["recency_shift"]["paired_vs_LIRS"]["LRU"]["mean_diff"] > 0 and summary["recency_shift"]["paired_vs_LIRS"]["LRU"]["t_stat"] > T_CRIT
    if scan_beats_all and shift_beats_lru:
        verdict = "成立"
    elif scan_beats_all:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out = {"seeds": seeds, "cap": cap, "trace_len": 4000, "t_crit": T_CRIT, "verdict": verdict, "summary": summary}
    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5), dpi=140)
    methods = ["LIRS", "LRU", "CLOCK", "FIFO"]
    colors = ["#2563eb", "#f97316", "#10b981", "#64748b"]
    for ax, (wl, title) in zip(axes, [("scan_mixed", "Scan-Mixed Workload (Hot=48 + Scan=96, n=4000)"),
                                      ("recency_shift", "Phase-Shift Recency Workload (n=4000)")]):
        means = [summary[wl][m]["mean"] * 100 for m in methods]
        sds = [summary[wl][m]["sd"] * 100 for m in methods]
        bars = ax.bar(methods, means, yerr=sds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel("Hit Rate (% ± 1 SD)")
        ax.set_ylim(0, 108)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width()/2, val + sd + 2.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P11: LIRS vs LRU/CLOCK/FIFO (C=64, 12 Seeds, ±1 SD) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.2, fontweight="bold")
    plt.tight_layout()
    plt.savefig("benchmark_plot.png", dpi=140)
    print(f"P11 DONE verdict={verdict} scan_LIRS={summary['scan_mixed']['LIRS']['mean']:.4f} scan_LRU={summary['scan_mixed']['LRU']['mean']:.4f} shift_LIRS={summary['recency_shift']['LIRS']['mean']:.4f} shift_LRU={summary['recency_shift']['LRU']['mean']:.4f}")

if __name__ == "__main__":
    main()
