#!/usr/bin/env python3
"""Streaming Sketch Lab — HyperLogLog vs KMV & Count-Min vs Conservative Update (Batch 4 P13 - Exploratory R&D)
Refutable Hypotheses:
  H1 (Cardinality): From-scratch HyperLogLog achieves empirical relative RMSE <= 1.3 * (1.04 / sqrt(m))
     across precision p in {6, 8, 10} (10 seeds, N=25,000 distinct items) using <= 1 KB at p=10.
  H2 (Frequency): Conservative-Update Count-Min Sketch (CMS-CU) reduces mean overestimation error
     by >= 40% vs standard Count-Min Sketch (CMS) on Zipfian streams at identical memory budget.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _hash64(val: str, seed: int = 0) -> int:
    h = hashlib.blake2b(f"{seed}:{val}".encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(h, "big")


class HyperLogLog:
    def __init__(self, p: int = 8, seed: int = 0):
        self.p = p
        self.m = 1 << p
        self.seed = seed
        self.regs = bytearray(self.m)
        if self.m == 16:
            self.alpha = 0.673
        elif self.m == 32:
            self.alpha = 0.697
        elif self.m == 64:
            self.alpha = 0.709
        else:
            self.alpha = 0.7213 / (1.0 + 1.079 / self.m)

    def add(self, item: str) -> None:
        x = _hash64(item, self.seed)
        idx = x >> (64 - self.p)
        rem = x & ((1 << (64 - self.p)) - 1)
        # Position of leftmost 1-bit in (64-p)-bit suffix (1-indexed)
        rho = (64 - self.p) - rem.bit_length() + 1 if rem != 0 else (64 - self.p) + 1
        if rho > self.regs[idx]:
            self.regs[idx] = rho

    def estimate(self) -> float:
        inv_sum = sum(2.0 ** (-r) for r in self.regs)
        raw = self.alpha * (self.m ** 2) / inv_sum
        zeros = self.regs.count(0)
        if raw <= 2.5 * self.m and zeros > 0:
            return self.m * math.log(self.m / zeros)
        return raw


class CountMinSketch:
    def __init__(self, width: int, depth: int, conservative: bool = False, seed: int = 0):
        self.w = width
        self.d = depth
        self.conservative = conservative
        self.seed = seed
        self.table = [[0] * width for _ in range(depth)]

    def _indices(self, item: str):
        return [_hash64(item, self.seed + r * 997) % self.w for r in range(self.d)]

    def add(self, item: str, count: int = 1) -> None:
        idxs = self._indices(item)
        if not self.conservative:
            for r, c in enumerate(idxs):
                self.table[r][c] += count
        else:
            cur_min = min(self.table[r][c] for r, c in enumerate(idxs))
            target = cur_min + count
            for r, c in enumerate(idxs):
                if self.table[r][c] < target:
                    self.table[r][c] = target

    def query(self, item: str) -> int:
        return min(self.table[r][c] for r, c in enumerate(self._indices(item)))


def run_benchmark(out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = list(range(1, 11))
    n_distinct = 25000
    ps = [6, 8, 10]

    hll_res = {}
    for p in ps:
        m = 1 << p
        rel_errs = []
        for s in seeds:
            hll = HyperLogLog(p=p, seed=s)
            for i in range(n_distinct):
                hll.add(f"k:{i}")
            est = hll.estimate()
            rel_errs.append((est - n_distinct) / n_distinct)
        rmse = float(np.sqrt(np.mean(np.square(rel_errs))))
        theory = 1.04 / math.sqrt(m)
        hll_res[str(p)] = {
            "m": m,
            "bytes": m,
            "empirical_rmse_pct": round(rmse * 100.0, 2),
            "theory_rse_pct": round(theory * 100.0, 2),
        }

    # Count-Min vs Conservative Update on Zipfian stream
    widths = [128, 256, 512]
    depth = 4
    cms_res = {}
    rng = np.random.default_rng(42)
    ranks = np.arange(1, 2001, dtype=np.float64)
    probs = (1.0 / (ranks ** 1.1))
    probs /= probs.sum()
    stream = [f"item:{x}" for x in rng.choice(2000, size=12000, p=probs)]
    exact: Dict[str, int] = {}
    for x in stream:
        exact[x] = exact.get(x, 0) + 1

    for w in widths:
        err_std_all, err_cu_all = [], []
        for s in seeds[:5]:
            c_std = CountMinSketch(w, depth, conservative=False, seed=s * 17)
            c_cu = CountMinSketch(w, depth, conservative=True, seed=s * 17)
            for x in stream:
                c_std.add(x)
                c_cu.add(x)
            err_std_all.append(float(np.mean([c_std.query(k) - v for k, v in exact.items()])))
            err_cu_all.append(float(np.mean([c_cu.query(k) - v for k, v in exact.items()])))
        m_std, m_cu = float(np.mean(err_std_all)), float(np.mean(err_cu_all))
        red_pct = (1.0 - m_cu / max(1e-9, m_std)) * 100.0
        cms_res[str(w)] = {
            "std_mean_overest": round(m_std, 2),
            "cu_mean_overest": round(m_cu, 2),
            "error_reduction_pct": round(red_pct, 2),
        }

    summary = {
        "n_distinct": n_distinct,
        "hll": hll_res,
        "cms": cms_res,
        "hypothesis_check": {
            "hll_p10_rmse_pct": hll_res["10"]["empirical_rmse_pct"],
            "hll_p10_theory_pct": hll_res["10"]["theory_rse_pct"],
            "hll_within_130pct_theory": all(
                v["empirical_rmse_pct"] <= 1.3 * v["theory_rse_pct"] for v in hll_res.values()
            ),
            "cms_w256_error_reduction_pct": cms_res["256"]["error_reduction_pct"],
            "cms_cu_cuts_error_ge_40pct": bool(cms_res["256"]["error_reduction_pct"] >= 40.0),
        },
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=150)
    xs = np.arange(len(ps))
    axes[0].bar(xs - 0.18, [hll_res[str(p)]["empirical_rmse_pct"] for p in ps], 0.35, label="Empirical RMSE (10 Seeds)", color="#2563eb")
    axes[0].bar(xs + 0.18, [hll_res[str(p)]["theory_rse_pct"] for p in ps], 0.35, label="Theory 1.04/√m", color="#94a3b8")
    axes[0].set_xticks(xs)
    axes[0].set_xticklabels([f"p={p}\n({1<<p}B)" for p in ps])
    axes[0].set_ylabel("Relative Error (%)")
    axes[0].set_title("HyperLogLog Cardinality Error vs Theory", fontsize=11, fontweight="bold")
    axes[0].grid(True, axis="y", alpha=0.25)
    axes[0].legend(fontsize=9)

    xw = np.arange(len(widths))
    axes[1].bar(xw - 0.18, [cms_res[str(w)]["std_mean_overest"] for w in widths], 0.35, label="Standard Count-Min", color="#dc2626")
    axes[1].bar(xw + 0.18, [cms_res[str(w)]["cu_mean_overest"] for w in widths], 0.35, label="Conservative Update (CMS-CU)", color="#059669")
    axes[1].set_xticks(xw)
    axes[1].set_xticklabels([f"w={w}" for w in widths])
    axes[1].set_ylabel("Mean Frequency Overestimation")
    axes[1].set_title("Count-Min Sketch vs Conservative Update (Zipf)", fontsize=11, fontweight="bold")
    axes[1].grid(True, axis="y", alpha=0.25)
    axes[1].legend(fontsize=9)

    fig.suptitle("Streaming Sketch Lab: HyperLogLog & Count-Min Conservative Update", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "sketch_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    res = run_benchmark(Path(__file__).parent / "results")
    print(json.dumps(res["hypothesis_check"], indent=2))
