#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): Streaming Heavy-Hitter Recovery — Count-Min vs Count-Min Conservative Update vs Space-Saving.

Preregistered Hypotheses:
- H1 (Conservative Update Error Reduction): Across 12 Zipfian streams (N=50,000, universe=10,000, s=1.1),
  at equal table size (w=512, d=4 = 2048 counters), Count-Min Conservative Update (CM-CU) cuts mean
  relative frequency overestimation error on the true Top-50 heavy hitters by >= 50% vs standard Count-Min (CM).
- H2 (Counter-Based Space-Saving Dominance): At equal counter count (2048 counters), Space-Saving achieves
  >= 95% Top-50 recall and >= 60% lower L1 relative error than standard Count-Min on both s=1.1 and s=1.4 Zipf streams.

V3 Upgrades:
- Preserves the preregistered 2048-counter comparison intact (no moving goalposts).
- Adds two V3 diagnostic arms addressing independent reviewer findings:
  1. CountMin_CU_Heap: True streaming CM-CU + bounded Top-50 tracker (zero exact.keys() oracle leakage).
  2. SpaceSaving_EqualBytes: Equal-byte-budget arm (capacity=512, modeling ~4x bytes/entry vs bare int64 CM counter).
"""
from __future__ import annotations

import argparse
import heapq
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


class CountMinSketch:
    def __init__(self, width: int, depth: int, seed: int, conservative: bool = False) -> None:
        self.w = width
        self.d = depth
        self.conservative = conservative
        rng = np.random.default_rng(seed)
        self.a = rng.integers(1, 2147483646, size=depth, dtype=np.int64)
        self.b = rng.integers(0, 2147483646, size=depth, dtype=np.int64)
        self.p = 2147483647
        self.table = np.zeros((depth, width), dtype=np.int64)

    def _cols(self, item: int) -> np.ndarray:
        return ((self.a * item + self.b) % self.p) % self.w

    def update_batch(self, items: np.ndarray) -> None:
        if not self.conservative:
            for r in range(self.d):
                cols = ((self.a[r] * items + self.b[r]) % self.p) % self.w
                np.add.at(self.table[r], cols, 1)
        else:
            rows = np.arange(self.d)
            for x in items:
                cols = ((self.a * int(x) + self.b) % self.p) % self.w
                vals = self.table[rows, cols]
                mn = vals.min()
                mask = vals == mn
                self.table[rows[mask], cols[mask]] = mn + 1

    def update_stream_with_topk_heap(self, items: np.ndarray, k: int) -> list[int]:
        """True streaming CM-CU + bounded k-item min-heap tracker (no exact key oracle)."""
        rows = np.arange(self.d)
        in_heap: dict[int, int] = {}
        heap: list[tuple[int, int]] = []
        for x in items:
            xi = int(x)
            cols = ((self.a * xi + self.b) % self.p) % self.w
            vals = self.table[rows, cols]
            mn = int(vals.min())
            mask = vals == mn
            est = mn + 1
            self.table[rows[mask], cols[mask]] = est
            if xi in in_heap:
                in_heap[xi] = est
                heapq.heappush(heap, (est, xi))
            elif len(in_heap) < k:
                in_heap[xi] = est
                heapq.heappush(heap, (est, xi))
            else:
                # Pop stale entries from min-heap
                while heap and in_heap.get(heap[0][1]) != heap[0][0]:
                    heapq.heappop(heap)
                if heap and est > heap[0][0]:
                    _, evicted = heapq.heappop(heap)
                    in_heap.pop(evicted, None)
                    in_heap[xi] = est
                    heapq.heappush(heap, (est, xi))
        return [item for item, _ in sorted(in_heap.items(), key=lambda kv: kv[1], reverse=True)[:k]]

    def query(self, item: int) -> int:
        cols = self._cols(item)
        return int(min(self.table[r, cols[r]] for r in range(self.d)))


def space_saving(items: np.ndarray, capacity: int) -> dict[int, int]:
    """Metwally-Agrawal-El Abbadi (2005) Space-Saving heavy-hitter tracker."""
    counts: dict[int, int] = {}
    for x in items:
        xi = int(x)
        if xi in counts:
            counts[xi] += 1
        elif len(counts) < capacity:
            counts[xi] = 1
        else:
            min_key = min(counts, key=counts.__getitem__)
            min_val = counts.pop(min_key)
            counts[xi] = min_val + 1
    return counts


def run_experiment(n_seeds: int = 12) -> dict:
    N = 50000
    U = 10000
    w, d = 512, 4
    total_counters = w * d  # 2048
    equal_bytes_cap = total_counters // 4  # 512 entries (~4x bytes/entry vs int64 counter)
    top_k = 50
    skews = [1.1, 1.4]
    methods = ["CountMin", "CountMin_CU", "CountMin_CU_Heap", "SpaceSaving", "SpaceSaving_EqualBytes"]

    raw_err = {str(s): {m: [] for m in methods} for s in skews}
    raw_rec = {str(s): {m: [] for m in methods} for s in skews}

    for s in skews:
        ranks = np.arange(1, U + 1, dtype=float)
        probs = (1.0 / (ranks ** s))
        probs /= probs.sum()
        for seed in range(n_seeds):
            rng = np.random.default_rng(131200 + int(s * 100) + seed)
            stream = rng.choice(U, size=N, p=probs)
            exact = Counter(int(x) for x in stream)
            true_top = [k for k, _ in exact.most_common(top_k)]
            true_top_set = set(true_top)
            cand_keys = list(exact.keys())

            cm = CountMinSketch(w, d, seed=5000 + seed, conservative=False)
            cm.update_batch(stream)
            cm_cu = CountMinSketch(w, d, seed=5000 + seed, conservative=True)
            cm_cu.update_batch(stream)
            cm_cu_heap = CountMinSketch(w, d, seed=5000 + seed, conservative=True)
            heap_top = cm_cu_heap.update_stream_with_topk_heap(stream, top_k)
            ss = space_saving(stream, capacity=total_counters)
            ss_eb = space_saving(stream, capacity=equal_bytes_cap)

            for m, est_fn, top_pred in [
                ("CountMin", cm.query, sorted(cand_keys, key=cm.query, reverse=True)[:top_k]),
                ("CountMin_CU", cm_cu.query, sorted(cand_keys, key=cm_cu.query, reverse=True)[:top_k]),
                ("CountMin_CU_Heap", cm_cu_heap.query, heap_top),
                ("SpaceSaving", lambda k: ss.get(k, 0), [k for k, _ in sorted(ss.items(), key=lambda kv: kv[1], reverse=True)[:top_k]]),
                ("SpaceSaving_EqualBytes", lambda k: ss_eb.get(k, 0), [k for k, _ in sorted(ss_eb.items(), key=lambda kv: kv[1], reverse=True)[:top_k]]),
            ]:
                rel_errs = [abs(est_fn(k) - exact[k]) / exact[k] for k in true_top]
                raw_err[str(s)][m].append(float(np.mean(rel_errs)))
                raw_rec[str(s)][m].append(len(set(top_pred) & true_top_set) / top_k * 100.0)

    summary: dict = {
        "config": {
            "n_seeds": n_seeds,
            "N": N,
            "U": U,
            "counters": total_counters,
            "equal_bytes_ss_capacity": equal_bytes_cap,
            "top_k": top_k,
        },
        "skews": {},
    }
    for s in skews:
        sk = str(s)
        summary["skews"][sk] = {
            m: {
                "mean_top50_rel_err": round(float(np.mean(raw_err[sk][m])), 5),
                "std_top50_rel_err": round(float(np.std(raw_err[sk][m], ddof=1)), 5),
                "mean_top50_recall_pct": round(float(np.mean(raw_rec[sk][m])), 2),
            }
            for m in methods
        }

    e_cm_11 = summary["skews"]["1.1"]["CountMin"]["mean_top50_rel_err"]
    e_cu_11 = summary["skews"]["1.1"]["CountMin_CU"]["mean_top50_rel_err"]
    e_ss_11 = summary["skews"]["1.1"]["SpaceSaving"]["mean_top50_rel_err"]
    e_cm_14 = summary["skews"]["1.4"]["CountMin"]["mean_top50_rel_err"]
    e_ss_14 = summary["skews"]["1.4"]["SpaceSaving"]["mean_top50_rel_err"]

    summary["derived"] = {
        "h1_cu_err_cut_vs_cm_s11_pct": round((1.0 - e_cu_11 / max(1e-12, e_cm_11)) * 100.0, 2),
        "h2_ss_recall_s11_pct": summary["skews"]["1.1"]["SpaceSaving"]["mean_top50_recall_pct"],
        "h2_ss_recall_s14_pct": summary["skews"]["1.4"]["SpaceSaving"]["mean_top50_recall_pct"],
        "h2_ss_err_cut_vs_cm_s11_pct": round((1.0 - e_ss_11 / max(1e-12, e_cm_11)) * 100.0, 2),
        "h2_ss_err_cut_vs_cm_s14_pct": round((1.0 - e_ss_14 / max(1e-12, e_cm_14)) * 100.0, 2),
        "diag_cm_cu_heap_recall_s11_pct": summary["skews"]["1.1"]["CountMin_CU_Heap"]["mean_top50_recall_pct"],
        "diag_ss_equal_bytes_rel_err_s11": summary["skews"]["1.1"]["SpaceSaving_EqualBytes"]["mean_top50_rel_err"],
        "diag_ss_equal_bytes_recall_s11_pct": summary["skews"]["1.1"]["SpaceSaving_EqualBytes"]["mean_top50_recall_pct"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    skews = ["1.1", "1.4"]
    s_lbl = ["Moderate Skew\n(Zipf s = 1.1)", "High Skew\n(Zipf s = 1.4)"]
    methods = [
        ("CountMin", "#dc2626", "Count-Min"),
        ("CountMin_CU", "#f59e0b", "CM-CU (oracle keys)"),
        ("CountMin_CU_Heap", "#a855f7", "CM-CU + Top-50 Heap"),
        ("SpaceSaving", "#2563eb", "Space-Saving (2048)"),
        ("SpaceSaving_EqualBytes", "#16a34a", "Space-Saving (512, eq-B)"),
    ]
    x = np.arange(len(skews))
    w = 0.16
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9), dpi=140)

    max_err = 0.0
    for idx, (m, col, lbl) in enumerate(methods):
        ys = [summary["skews"][s][m]["mean_top50_rel_err"] * 100.0 for s in skews]
        max_err = max(max_err, max(ys))
        bars = ax1.bar(x + (idx - 2) * w, ys, w, color=col, label=lbl)
        for b, y in zip(bars, ys):
            ax1.text(b.get_x() + b.get_width() / 2.0, y + max(0.3, max_err * 0.02), f"{y:.2f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
        recs = [summary["skews"][s][m]["mean_top50_recall_pct"] for s in skews]
        bars2 = ax2.bar(x + (idx - 2) * w, recs, w, color=col, label=lbl)
        for b, y in zip(bars2, recs):
            ax2.text(b.get_x() + b.get_width() / 2.0, y + 1.4, f"{y:.1f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold")

    ax1.set_ylim(0, max_err * 1.28)
    ax1.set_xticks(x)
    ax1.set_xticklabels(s_lbl)
    ax1.set_ylabel("Top-50 Mean Relative Frequency Error (%)")
    ax1.set_title("Frequency Error (2048 Counters + Equal-Byte Arm)", fontsize=9.8, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=7.6)

    ax2.set_ylim(0, 120)
    ax2.set_xticks(x)
    ax2.set_xticklabels(s_lbl)
    ax2.set_ylabel("Top-50 Heavy-Hitter Recall (%)")
    ax2.set_title("Top-50 Recovery (Incl. True Streaming Heap)", fontsize=9.8, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=7.6, loc="lower right")

    fig.suptitle("Streaming Heavy-Hitter Sketches: Count-Min vs CM-CU vs Space-Saving (12 Seeds, V3)", fontsize=10.6, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(0)
    stream = rng.choice(500, size=5000, p=(1.0 / np.arange(1, 501) ** 1.2) / np.sum(1.0 / np.arange(1, 501) ** 1.2))
    cm = CountMinSketch(128, 4, seed=1, conservative=False)
    cm.update_batch(stream)
    cu = CountMinSketch(128, 4, seed=1, conservative=True)
    cu.update_batch(stream)
    cu_h = CountMinSketch(128, 4, seed=1, conservative=True)
    top10 = cu_h.update_stream_with_topk_heap(stream, 10)
    assert cu.query(0) <= cm.query(0) and cu.query(0) >= int(np.sum(stream == 0))
    assert 0 in top10 and len(top10) == 10
    print(f"heavy_hitter_lab self-test: PASS (exact={int(np.sum(stream==0))}, CM-CU={cu.query(0)}, CM={cm.query(0)}, heap_top0={top10[0]})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
