#!/usr/bin/env python3
"""Exploratory R&D (P15): CLOCK-Pro (Jiang, Chen & Zhang, USENIX ATC 2005) vs LRU, LFU & FIFO Cache Replacement."""
from __future__ import annotations
import json, math, random
from collections import OrderedDict, deque
from pathlib import Path
from typing import Dict, List, Optional
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [401 + i * 29 for i in range(12)]
CAP = 64
TRACE_LEN = 6000
T_CRIT_DF11 = 2.201


class _Node:
    __slots__ = ("key", "hot", "resident", "ref", "in_test", "prev", "next")

    def __init__(self, key: int, hot: bool, resident: bool, in_test: bool) -> None:
        self.key = key
        self.hot = hot
        self.resident = resident
        self.ref = False
        self.in_test = in_test
        self.prev: Optional[_Node] = None
        self.next: Optional[_Node] = None


def sim_clock_pro(trace: List[int], cap: int) -> float:
    """Faithful CLOCK-Pro (USENIX ATC 2005) with HOT, resident COLD, non-resident TEST ghosts & adaptive m_cold."""
    if not trace or cap <= 0:
        return 0.0
    if cap == 1:
        # Degenerate capacity=1 reduces to 1-slot recency cache
        last: Optional[int] = None
        hits = 0
        for k in trace:
            if k == last:
                hits += 1
            else:
                last = k
        return hits / len(trace)

    nodes: Dict[int, _Node] = {}
    hand_hot: Optional[_Node] = None
    hand_cold: Optional[_Node] = None
    hand_test: Optional[_Node] = None
    n_hot = 0
    n_cold = 0
    n_test = 0
    m_cold = max(1, cap // 2)  # adaptive target for resident cold pages, bounded in [1, cap - 1]
    hits = 0

    def insert_behind_hot(node: _Node) -> None:
        nonlocal hand_hot, hand_cold, hand_test
        if hand_hot is None:
            node.prev = node.next = node
            hand_hot = hand_cold = hand_test = node
        else:
            prev_n = hand_hot.prev
            assert prev_n is not None
            prev_n.next = node
            node.prev = prev_n
            node.next = hand_hot
            hand_hot.prev = node

    def remove_node(node: _Node) -> None:
        nonlocal hand_hot, hand_cold, hand_test
        del nodes[node.key]
        if node.next is node:
            hand_hot = hand_cold = hand_test = None
            node.prev = node.next = None
            return
        nxt = node.next
        prv = node.prev
        assert nxt is not None and prv is not None
        prv.next = nxt
        nxt.prev = prv
        if hand_hot is node:
            hand_hot = nxt
        if hand_cold is node:
            hand_cold = nxt
        if hand_test is node:
            hand_test = nxt
        node.prev = node.next = None

    def run_hand_test() -> None:
        nonlocal hand_test, n_test, m_cold
        if hand_test is None:
            return
        steps = 0
        max_steps = len(nodes) + 2
        while hand_test is not None and steps < max_steps:
            steps += 1
            cur = hand_test
            hand_test = cur.next
            if not cur.hot and cur.in_test:
                cur.in_test = False
                if not cur.resident:
                    remove_node(cur)
                    n_test -= 1
                    m_cold = max(1, m_cold - 1)
                    return

    def run_hand_hot() -> None:
        nonlocal hand_hot, n_hot, n_cold, n_test, m_cold
        if hand_hot is None:
            return
        guard = 0
        max_guard = (len(nodes) + 4) * 3
        while n_hot > cap - m_cold and n_hot > 0 and hand_hot is not None and guard < max_guard:
            guard += 1
            cur = hand_hot
            hand_hot = cur.next
            if cur.hot:
                if cur.ref:
                    cur.ref = False
                else:
                    cur.hot = False
                    cur.in_test = False
                    n_hot -= 1
                    n_cold += 1
            else:
                if cur.in_test:
                    cur.in_test = False
                    if not cur.resident:
                        remove_node(cur)
                        n_test -= 1
                        m_cold = max(1, m_cold - 1)

    def evict_cold() -> None:
        nonlocal hand_cold, n_hot, n_cold, n_test
        if n_cold == 0:
            run_hand_hot()
        guard = 0
        max_guard = (len(nodes) + 4) * 4
        while n_hot + n_cold >= cap and guard < max_guard:
            guard += 1
            if n_cold == 0:
                run_hand_hot()
                if n_cold == 0 and hand_hot is not None:
                    # Force demote one hot page if all had ref=True
                    cur_h = hand_hot
                    if cur_h.hot:
                        cur_h.hot = False
                        cur_h.ref = False
                        cur_h.in_test = False
                        n_hot -= 1
                        n_cold += 1
                        hand_hot = cur_h.next
                continue
            assert hand_cold is not None
            cur = hand_cold
            hand_cold = cur.next
            if not cur.hot and cur.resident:
                if cur.ref:
                    cur.ref = False
                    if cur.in_test:
                        cur.hot = True
                        cur.in_test = False
                        n_cold -= 1
                        n_hot += 1
                        if n_hot > cap - m_cold:
                            run_hand_hot()
                else:
                    n_cold -= 1
                    if cur.in_test:
                        cur.resident = False
                        n_test += 1
                        while n_test > cap:
                            run_hand_test()
                    else:
                        remove_node(cur)
                    return

    for k in trace:
        existing = nodes.get(k)
        if existing is not None and existing.resident:
            hits += 1
            existing.ref = True
            continue

        if existing is not None and not existing.resident:
            # Non-resident TEST ghost hit -> adapt m_cold upward and promote to HOT
            m_cold = min(cap - 1, m_cold + 1)
            remove_node(existing)
            n_test -= 1
            if n_hot + n_cold >= cap:
                evict_cold()
            promoted = _Node(k, hot=True, resident=True, in_test=False)
            nodes[k] = promoted
            insert_behind_hot(promoted)
            n_hot += 1
            if n_hot > cap - m_cold:
                run_hand_hot()
            continue

        # Brand-new page miss -> admit as resident COLD in test period
        if n_hot + n_cold >= cap:
            evict_cold()
        fresh = _Node(k, hot=False, resident=True, in_test=True)
        nodes[k] = fresh
        insert_behind_hot(fresh)
        n_cold += 1
        while n_test > cap:
            run_hand_test()

    return hits / len(trace)


def sim_lru(trace: List[int], cap: int) -> float:
    if not trace or cap <= 0:
        return 0.0
    od: OrderedDict[int, None] = OrderedDict()
    hits = 0
    for k in trace:
        if k in od:
            hits += 1
            od.move_to_end(k)
        else:
            if len(od) >= cap:
                od.popitem(last=False)
            od[k] = None
    return hits / len(trace)


def sim_lfu(trace: List[int], cap: int) -> float:
    if not trace or cap <= 0:
        return 0.0
    freq: Dict[int, int] = {}
    last_used: Dict[int, int] = {}
    hits = 0
    for t, k in enumerate(trace):
        if k in freq:
            hits += 1
            freq[k] += 1
            last_used[k] = t
        else:
            if len(freq) >= cap:
                victim = min(freq.keys(), key=lambda x: (freq[x], last_used[x]))
                del freq[victim]
                del last_used[victim]
            freq[k] = 1
            last_used[k] = t
    return hits / len(trace)


def sim_fifo(trace: List[int], cap: int) -> float:
    if not trace or cap <= 0:
        return 0.0
    q: deque[int] = deque()
    s = set()
    hits = 0
    for k in trace:
        if k in s:
            hits += 1
        else:
            if len(q) >= cap:
                s.remove(q.popleft())
            q.append(k)
            s.add(k)
    return hits / len(trace)


def gen_trace(regime: str, seed: int) -> List[int]:
    rng = random.Random(seed)
    if regime == "zipf_stationary":
        keys = list(range(1, 513))
        weights = [1.0 / (i ** 1.1) for i in keys]
        return rng.choices(keys, weights=weights, k=TRACE_LEN)
    if regime == "recency_phase_shift":
        trace = []
        for phase in range(4):
            base = phase * 56
            hot = list(range(base, base + 48))
            cold = list(range(base + 48, base + 128))
            for _ in range(TRACE_LEN // 4):
                if rng.random() < 0.88:
                    trace.append(rng.choice(hot))
                else:
                    trace.append(rng.choice(cold))
        return trace
    if regime == "sequential_scan_pollution":
        trace = []
        hot = list(range(1, 41))
        scan_cursor = 1000
        i = 0
        while len(trace) < TRACE_LEN:
            if i % 600 == 450:
                for s in range(96):
                    if len(trace) < TRACE_LEN:
                        trace.append(scan_cursor + s)
                scan_cursor += 96
            else:
                trace.append(rng.choice(hot) if rng.random() < 0.90 else rng.randint(200, 400))
            i += 1
        return trace
    raise ValueError(regime)


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def run() -> None:
    # Edge-case guards verification
    for fn in (sim_clock_pro, sim_lru, sim_lfu, sim_fifo):
        assert fn([], CAP) == 0.0
        assert fn([1, 2, 1], 0) == 0.0
        assert abs(fn([1, 1, 2, 2], 1) - 0.5) < 1e-9

    regimes = ["zipf_stationary", "recency_phase_shift", "sequential_scan_pollution"]
    algos = {"CLOCK-Pro": sim_clock_pro, "LRU": sim_lru, "LFU": sim_lfu, "FIFO": sim_fifo}
    methods = list(algos.keys())
    raw: Dict[str, Dict[str, List[float]]] = {r: {m: [] for m in methods} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            tr = gen_trace(r, s)
            for m, fn in algos.items():
                raw[r][m].append(fn(tr, CAP) * 100.0)

    summary = {}
    cpro_wins = 0
    for r in regimes:
        stats = {}
        for m in methods:
            vals = raw[r][m]
            mu = sum(vals) / len(vals)
            sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
            stats[m] = {"mean_hit_pct": round(mu, 3), "std": round(sd, 3)}
        tests = {
            f"CLOCK-Pro_vs_{other}": paired_t_df11(raw[r]["CLOCK-Pro"], raw[r][other])
            for other in ("LRU", "LFU", "FIFO")
        }
        best = max(methods, key=lambda m: stats[m]["mean_hit_pct"])
        if best == "CLOCK-Pro" and all(t["significant"] and t["mean_diff"] > 0 for t in tests.values()):
            cpro_wins += 1
        summary[r] = {"stats": stats, "paired_t_tests": tests, "best_method": best}

    if cpro_wins == 3:
        verdict = "成立"
    elif cpro_wins >= 1:
        verdict = "有条件成立"
    else:
        beats_lru_scan = summary["sequential_scan_pollution"]["paired_t_tests"]["CLOCK-Pro_vs_LRU"]["significant"] and summary["sequential_scan_pollution"]["paired_t_tests"]["CLOCK-Pro_vs_LRU"]["mean_diff"] > 0
        beats_lfu_shift = summary["recency_phase_shift"]["paired_t_tests"]["CLOCK-Pro_vs_LFU"]["significant"] and summary["recency_phase_shift"]["paired_t_tests"]["CLOCK-Pro_vs_LFU"]["mean_diff"] > 0
        verdict = "部分成立" if (beats_lru_scan and beats_lfu_shift) else "已否证"

    out = {
        "project": "clock-pro-vs-lru-lfu-fifo-cache-lab--gem59e2--p15",
        "hypothesis": "CLOCK-Pro (adaptive hot/cold/test ghost replacement) achieves strictly higher cache hit rate than LRU, LFU, and FIFO across stationary Zipf, recency phase-shift, and sequential scan pollution workloads.",
        "seeds": SEEDS,
        "cache_capacity": CAP,
        "trace_length": TRACE_LEN,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "official_verdict": verdict,
        "clock_pro_strict_wins_out_of_3": cpro_wins,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6), dpi=150)
    colors = ["#2563eb", "#16a34a", "#d97706", "#64748b"]
    titles = {
        "zipf_stationary": "Zipf Stationary (a=1.1)",
        "recency_phase_shift": "Recency Phase-Shift",
        "sequential_scan_pollution": "Sequential Scan Pollution",
    }
    for ax, r in zip(axes, regimes):
        means = [summary[r]["stats"][m]["mean_hit_pct"] for m in methods]
        stds = [summary[r]["stats"][m]["std"] for m in methods]
        bars = ax.bar(range(len(methods)), means, yerr=stds, capsize=4, color=colors, width=0.6)
        ax.set_ylim(0, 108)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + 2.2, f"{m:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_xticks(range(len(methods)))
        ax.set_xticklabels(methods, fontsize=9)
        ax.set_title(titles[r], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Cache Hit Rate (%, higher better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P15: CLOCK-Pro vs LRU / LFU / FIFO (12 seeds, C={CAP}) | Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"))
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict}, clock_pro_wins={cpro_wins}/3, best={[summary[r]['best_method'] for r in regimes]}")


if __name__ == "__main__":
    run()
