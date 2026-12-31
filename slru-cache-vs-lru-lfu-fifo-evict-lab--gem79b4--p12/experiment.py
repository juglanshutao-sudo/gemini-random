#!/usr/bin/env python3
"""12-seed reproducible benchmark: Segmented LRU (SLRU) vs LRU vs LFU vs FIFO cache eviction."""
from __future__ import annotations
import json, math, os, random
from collections import OrderedDict, defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [7921 + i for i in range(12)]
CAP = 64
OPS = 6000
T_CRIT = 2.201
VERDICT_EN = {"成立": "Confirmed", "有条件成立": "Conditional", "部分成立": "Partial", "已否证": "Falsified"}

def gen_trace(kind: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    weights = [1.0 / ((i + 1) ** 1.05) for i in range(256)]
    tot = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / tot
        cdf.append(acc)
    def zipf_key(offset=0):
        u = rng.random()
        lo, hi = 0, len(cdf) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if cdf[mid] < u: lo = mid + 1
            else: hi = mid
        return offset + lo

    trace = []
    if kind == "zipf_stationary":
        for _ in range(OPS):
            trace.append(zipf_key(0))
    elif kind == "scan_pollution":
        scan_id = 10000
        for i in range(OPS):
            if (i % 200) < 75:
                trace.append(scan_id); scan_id += 1
            else:
                trace.append(zipf_key(0))
    elif kind == "phase_shift":
        for i in range(OPS):
            if i < OPS // 2:
                trace.append(zipf_key(0))
            else:
                trace.append(zipf_key(500))
    return trace

def sim_lru(trace: list[int], cap: int) -> float:
    od: OrderedDict[int, None] = OrderedDict()
    hits = 0
    for k in trace:
        if k in od:
            hits += 1; od.move_to_end(k)
        else:
            if len(od) >= cap: od.popitem(last=False)
            od[k] = None
        assert len(od) <= cap
    return hits / len(trace)

def sim_fifo(trace: list[int], cap: int) -> float:
    od: OrderedDict[int, None] = OrderedDict()
    hits = 0
    for k in trace:
        if k in od:
            hits += 1
        else:
            if len(od) >= cap: od.popitem(last=False)
            od[k] = None
        assert len(od) <= cap
    return hits / len(trace)

def sim_lfu(trace: list[int], cap: int) -> float:
    freq: dict[int, int] = {}
    buckets: dict[int, OrderedDict[int, None]] = defaultdict(OrderedDict)
    min_f = 0
    hits = 0
    for k in trace:
        if k in freq:
            hits += 1
            f = freq[k]
            del buckets[f][k]
            if f == min_f and not buckets[f]:
                min_f += 1
            freq[k] = f + 1
            buckets[f + 1][k] = None
        else:
            if len(freq) >= cap:
                evk, _ = buckets[min_f].popitem(last=False)
                del freq[evk]
            freq[k] = 1
            buckets[1][k] = None
            min_f = 1
        assert len(freq) <= cap
    return hits / len(trace)

def sim_slru(trace: list[int], cap: int, prot_ratio: float = 0.8) -> float:
    if cap <= 1:
        return sim_lru(trace, cap)
    prot_cap = min(cap - 1, max(1, int(cap * prot_ratio)))
    prob_cap = cap - prot_cap
    prob: OrderedDict[int, None] = OrderedDict()
    prot: OrderedDict[int, None] = OrderedDict()
    hits = 0
    for k in trace:
        if k in prot:
            hits += 1
            prot.move_to_end(k)
        elif k in prob:
            hits += 1
            del prob[k]
            if len(prot) >= prot_cap:
                demoted, _ = prot.popitem(last=False)
                prob[demoted] = None
            prot[k] = None
        else:
            if len(prob) >= prob_cap:
                prob.popitem(last=False)
            prob[k] = None
        assert len(prob) + len(prot) <= cap
    return hits / len(trace)

def paired_t(xs: list[float], ys: list[float]) -> tuple[float, float | None, bool]:
    diffs = [x - y for x, y in zip(xs, ys)]
    m = sum(diffs) / len(diffs)
    var = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
    if var <= 1e-18:
        return m, None, True
    se = math.sqrt(var / len(diffs))
    return m, m / se, False

def main() -> None:
    workloads = ["zipf_stationary", "scan_pollution", "phase_shift"]
    summary = {}
    for wk in workloads:
        slru_r, lru_r, lfu_r, fifo_r = [], [], [], []
        for s in SEEDS:
            tr = gen_trace(wk, s)
            slru_r.append(sim_slru(tr, CAP))
            lru_r.append(sim_lru(tr, CAP))
            lfu_r.append(sim_lfu(tr, CAP))
            fifo_r.append(sim_fifo(tr, CAP))
        d_lru, t_lru, det_lru = paired_t(slru_r, lru_r)
        d_lfu, t_lfu, det_lfu = paired_t(slru_r, lfu_r)
        d_fifo, t_fifo, det_fifo = paired_t(slru_r, fifo_r)
        beats_lru = (d_lru > 0) if det_lru else (d_lru > 0 and t_lru is not None and abs(t_lru) > T_CRIT)
        beats_lfu = (d_lfu > 0) if det_lfu else (d_lfu > 0 and t_lfu is not None and abs(t_lfu) > T_CRIT)
        beats_fifo = (d_fifo > 0) if det_fifo else (d_fifo > 0 and t_fifo is not None and abs(t_fifo) > T_CRIT)
        summary[wk] = {
            "slru_hit_pct": round(100 * sum(slru_r)/len(slru_r), 3),
            "lru_hit_pct": round(100 * sum(lru_r)/len(lru_r), 3),
            "lfu_hit_pct": round(100 * sum(lfu_r)/len(lfu_r), 3),
            "fifo_hit_pct": round(100 * sum(fifo_r)/len(fifo_r), 3),
            "t_slru_vs_lru": None if t_lru is None else round(t_lru, 3),
            "t_slru_vs_lfu": None if t_lfu is None else round(t_lfu, 3),
            "t_slru_vs_fifo": None if t_fifo is None else round(t_fifo, 3),
            "slru_beats_lru_sig": beats_lru,
            "slru_beats_lfu_sig": beats_lfu,
            "slru_beats_fifo_sig": beats_fifo,
        }

    scan_win_lru = summary["scan_pollution"]["slru_beats_lru_sig"] and summary["scan_pollution"]["slru_beats_fifo_sig"]
    phase_win_lfu = summary["phase_shift"]["slru_beats_lfu_sig"]
    all_win = all(
        summary[wk]["slru_beats_lru_sig"] and summary[wk]["slru_beats_lfu_sig"] and summary[wk]["slru_beats_fifo_sig"]
        for wk in workloads
    )
    if all_win:
        verdict = "成立"
    elif scan_win_lru and phase_win_lfu:
        verdict = "有条件成立"
    elif scan_win_lru or phase_win_lfu:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {"seeds": len(SEEDS), "cap": CAP, "ops": OPS, "df": 11, "t_crit": T_CRIT, "verdict": verdict, "workloads": summary}
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, ax = plt.subplots(figsize=(8.4, 4.4), dpi=140)
    x = range(len(workloads)); w = 0.2
    ax.bar([i - 1.5*w for i in x], [summary[k]["slru_hit_pct"] for k in workloads], width=w, label="SLRU (20/80)", color="#0284c7")
    ax.bar([i - 0.5*w for i in x], [summary[k]["lru_hit_pct"] for k in workloads], width=w, label="LRU", color="#10b981")
    ax.bar([i + 0.5*w for i in x], [summary[k]["lfu_hit_pct"] for k in workloads], width=w, label="LFU", color="#f59e0b")
    ax.bar([i + 1.5*w for i in x], [summary[k]["fifo_hit_pct"] for k in workloads], width=w, label="FIFO", color="#64748b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["Zipf Stationary", "Scan Pollution", "Phase Shift"])
    ax.set_ylabel("Cache Hit Rate (%, higher is better)")
    ax.set_title(f"P12: SLRU vs LRU vs LFU vs FIFO (cap={CAP}, 12 seeds, verdict={VERDICT_EN[verdict]})")
    ax.set_ylim(0, 88)
    ax.legend(frameon=False, ncol=4, loc="upper right")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"))
    plt.close(fig)
    print(f"[PASS] P12 SLRU verdict={verdict}: " + ", ".join(f"{k}(SLRU={summary[k]['slru_hit_pct']}% vs LRU={summary[k]['lru_hit_pct']}% vs LFU={summary[k]['lfu_hit_pct']}% vs FIFO={summary[k]['fifo_hit_pct']}%)" for k in workloads))

if __name__ == "__main__":
    main()
