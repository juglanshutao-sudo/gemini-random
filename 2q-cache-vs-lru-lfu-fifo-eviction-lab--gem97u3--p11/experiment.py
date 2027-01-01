#!/usr/bin/env python3
"""Exploratory R&D (P11): Johnson-Shasha 2Q Cache vs LRU, LFU & FIFO Eviction Lab."""
import json, math, random
from collections import OrderedDict, deque, defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [9711 + i for i in range(12)]
T_CRIT_DF11 = 2.201

def sim_lru(trace, cap):
    if not trace: return 0.0
    od = OrderedDict()
    hits = 0
    for k in trace:
        if k in od:
            hits += 1
            od.move_to_end(k)
        else:
            if len(od) >= cap:
                od.popitem(last=False)
            od[k] = True
    return hits / len(trace)

def sim_fifo(trace, cap):
    if not trace: return 0.0
    q = deque()
    s = set()
    hits = 0
    for k in trace:
        if k in s:
            hits += 1
        else:
            if len(s) >= cap:
                old = q.popleft()
                s.remove(old)
            q.append(k); s.add(k)
    return hits / len(trace)

def sim_lfu(trace, cap):
    if not trace: return 0.0
    freq = {}
    buckets = defaultdict(OrderedDict)
    min_f = 0
    hits = 0
    for k in trace:
        if k in freq:
            hits += 1
            f = freq[k]
            del buckets[f][k]
            if not buckets[f] and min_f == f:
                min_f += 1
            freq[k] = f + 1
            buckets[f + 1][k] = True
        else:
            if len(freq) >= cap:
                evict_k, _ = buckets[min_f].popitem(last=False)
                del freq[evict_k]
            freq[k] = 1
            buckets[1][k] = True
            min_f = 1
    return hits / len(trace)

def sim_2q(trace, cap):
    if not trace: return 0.0
    if cap < 2: return sim_lru(trace, cap)
    kin = max(1, cap // 4)
    am_cap = max(1, cap - kin)
    kout = max(1, cap // 2)
    a1in = OrderedDict()
    a1out = OrderedDict()
    am = OrderedDict()
    hits = 0
    for k in trace:
        if k in am:
            hits += 1
            am.move_to_end(k)
        elif k in a1in:
            hits += 1
        elif k in a1out:
            del a1out[k]
            if len(am) >= am_cap:
                am.popitem(last=False)
            am[k] = True
        else:
            if len(a1in) >= kin:
                old, _ = a1in.popitem(last=False)
                a1out[old] = True
                if len(a1out) > kout:
                    a1out.popitem(last=False)
            a1in[k] = True
    return hits / len(trace)

def gen_trace(regime, seed, n=6000, cap=64):
    rng = random.Random(seed)
    trace = []
    if regime == "R1_ScanPlusHot":
        hot = list(range(40))
        scan_base = 1000
        i = 0
        while len(trace) < n:
            if i % 400 == 250:
                for j in range(160):
                    trace.append(scan_base + j)
                scan_base += 160
            else:
                trace.append(rng.choice(hot))
            i += 1
        return trace[:n]
    elif regime == "R2_PhaseShiftZipf":
        # Zipf over 240 keys; shift hot keys halfway through
        weights = [1.0 / ((k + 1) ** 1.15) for k in range(240)]
        cum = np.cumsum(weights); cum /= cum[-1]
        for t in range(n):
            u = rng.random()
            idx = int(np.searchsorted(cum, u))
            key = idx if t < n // 2 else (idx + 500)
            trace.append(key)
        return trace
    elif regime == "R3_LoopingCyclic":
        # Cyclic loop of cap + 8 keys (72 keys > cap=64) with 10% random noise
        loop_len = cap + 8
        for t in range(n):
            if rng.random() < 0.10:
                trace.append(rng.randint(0, loop_len - 1))
            else:
                trace.append(t % loop_len)
        return trace
    raise ValueError(regime)

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = math.inf if mean_d > 0 else (-math.inf if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return mean_d, t_stat

def main():
    algos = {"2Q": sim_2q, "LRU": sim_lru, "LFU": sim_lfu, "FIFO": sim_fifo}
    regimes = ["R1_ScanPlusHot", "R2_PhaseShiftZipf", "R3_LoopingCyclic"]
    cap = 64
    raw = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            tr = gen_trace(r, s, n=6000, cap=cap)
            for a, fn in algos.items():
                raw[r][a].append(fn(tr, cap))

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {a: {"mean": float(np.mean(raw[r][a])), "std": float(np.std(raw[r][a], ddof=1))} for a in algos}
        ttests[r] = {}
        for base in ("LRU", "LFU", "FIFO"):
            md, ts = paired_t(raw[r]["2Q"], raw[r][base])
            ttests[r][f"2Q_vs_{base}"] = {
                "mean_diff": md,
                "t_stat": (999.0 if math.isinf(ts) and ts > 0 else (-999.0 if math.isinf(ts) else ts)),
                "sig_pos": bool(ts > T_CRIT_DF11),
                "sig_neg": bool(ts < -T_CRIT_DF11),
            }

    # Evaluate hypothesis:
    # H1: 2Q beats LRU on R1_ScanPlusHot AND beats LFU on R2_PhaseShiftZipf AND beats LRU on R3_LoopingCyclic
    c1 = ttests["R1_ScanPlusHot"]["2Q_vs_LRU"]["sig_pos"]
    c1_lfu = ttests["R1_ScanPlusHot"]["2Q_vs_LFU"]["sig_pos"]
    c2 = ttests["R2_PhaseShiftZipf"]["2Q_vs_LFU"]["sig_pos"]
    c3 = ttests["R3_LoopingCyclic"]["2Q_vs_LRU"]["sig_pos"]
    c3_lfu = ttests["R3_LoopingCyclic"]["2Q_vs_LFU"]["sig_pos"]
    if c1 and c2 and c3 and c3_lfu:
        verdict = "成立"
    elif c1 and c2:
        verdict = "有条件成立"
    elif c1 or c2:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "2q-cache-vs-lru-lfu-fifo-eviction-lab--gem97u3--p11",
        "seeds": SEEDS,
        "cache_capacity": cap,
        "verdict": verdict,
        "checks": {"R1_2Q_gt_LRU": c1, "R1_2Q_gt_LFU": c1_lfu, "R2_2Q_gt_LFU": c2, "R3_2Q_gt_LRU": c3, "R3_2Q_gt_LFU": c3_lfu},
        "summary": summary,
        "ttests": ttests,
    }
    base_dir = Path(__file__).parent
    (base_dir / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    colors = {"2Q": "#2563eb", "LRU": "#f97316", "LFU": "#16a34a", "FIFO": "#64748b"}
    names = ["2Q", "LRU", "LFU", "FIFO"]
    titles = ["R1: Hot Set + Seq Scans", "R2: Phase-Shift Zipf", "R3: Cyclic Loop (C+8)"]
    for ax, r, title in zip(axes, regimes, titles):
        means = [summary[r][a]["mean"] * 100 for a in names]
        stds = [summary[r][a]["std"] * 100 for a in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=[colors[a] for a in names], alpha=0.9, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Cache Hit Rate (%)", fontsize=10)
        ax.set_ylim(0, max(means) * 1.22 + 5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, m + max(stds) + 1.2, f"{m:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"2Q vs LRU / LFU / FIFO Cache Eviction (12 Seeds, C={cap}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P11_DONE verdict={verdict} R1(2Q={summary['R1_ScanPlusHot']['2Q']['mean']*100:.2f}%,LRU={summary['R1_ScanPlusHot']['LRU']['mean']*100:.2f}%) R2(2Q={summary['R2_PhaseShiftZipf']['2Q']['mean']*100:.2f}%,LFU={summary['R2_PhaseShiftZipf']['LFU']['mean']*100:.2f}%) R3(2Q={summary['R3_LoopingCyclic']['2Q']['mean']*100:.2f}%,LFU={summary['R3_LoopingCyclic']['LFU']['mean']*100:.2f}%)")

if __name__ == "__main__":
    main()
