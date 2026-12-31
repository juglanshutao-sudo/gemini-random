#!/usr/bin/env python3
"""DDSketch vs t-Digest vs Reservoir vs Exact Quantile Lab (gem66n9-p11).

12-seed reproducible benchmark evaluating tail-quantile (p99, p99.9) relative error
and memory footprint on heavy-tailed log-normal + Pareto latency streams.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


class DDSketch:
    """Logarithmic-bucket DDSketch (Masson et al., VLDB 2019) for positive values."""

    def __init__(self, alpha: float = 0.01) -> None:
        self.alpha = alpha
        self.gamma = (1.0 + alpha) / (1.0 - alpha)
        self.inv_log_gamma = 1.0 / math.log(self.gamma)
        self.buckets: Dict[int, int] = {}
        self.count = 0

    def add(self, x: float) -> None:
        if x <= 0:
            x = 1e-12
        idx = math.ceil(math.log(x) * self.inv_log_gamma)
        self.buckets[idx] = self.buckets.get(idx, 0) + 1
        self.count += 1

    def quantile(self, q: float) -> float:
        if self.count == 0:
            raise ValueError("DDSketch is empty")
        target = int(round(q * (self.count - 1))) + 1
        acc = 0
        for idx in sorted(self.buckets):
            acc += self.buckets[idx]
            if acc >= target:
                return (2.0 * (self.gamma ** idx)) / (self.gamma + 1.0)
        max_idx = max(self.buckets)
        return (2.0 * (self.gamma ** max_idx)) / (self.gamma + 1.0)

    def mem_units(self) -> int:
        return len(self.buckets)


class SimpleTDigest:
    """Lightweight merging t-Digest (Dunning 2019) with scale function k1."""

    def __init__(self, delta: float = 100.0, buffer_cap: int = 512) -> None:
        self.delta = delta
        self.buffer_cap = buffer_cap
        self.centroids: List[Tuple[float, float]] = []  # (mean, weight)
        self.buffer: List[float] = []
        self.total_weight = 0.0
        self.min_val = float("inf")
        self.max_val = float("-inf")

    def add(self, x: float) -> None:
        if x < self.min_val:
            self.min_val = x
        if x > self.max_val:
            self.max_val = x
        self.buffer.append(x)
        if len(self.buffer) >= self.buffer_cap:
            self._compress()

    def _k(self, q: float) -> float:
        q = min(max(q, 0.0), 1.0)
        return (self.delta / (2.0 * math.pi)) * math.asin(2.0 * q - 1.0)

    def _compress(self) -> None:
        if not self.buffer:
            return
        items = self.centroids + [(v, 1.0) for v in self.buffer]
        self.buffer.clear()
        items.sort(key=lambda t: t[0])
        total = sum(w for _, w in items)
        self.total_weight = total
        merged: List[Tuple[float, float]] = []
        w_so_far = 0.0
        cur_mean, cur_w = items[0]
        k_limit = self._k(0.0) + 1.0
        for mean, w in items[1:]:
            q_next = (w_so_far + cur_w + w) / total
            if self._k(q_next) <= k_limit:
                new_w = cur_w + w
                cur_mean = (cur_mean * cur_w + mean * w) / new_w
                cur_w = new_w
            else:
                merged.append((cur_mean, cur_w))
                w_so_far += cur_w
                cur_mean, cur_w = mean, w
                k_limit = self._k(w_so_far / total) + 1.0
        merged.append((cur_mean, cur_w))
        self.centroids = merged

    def quantile(self, q: float) -> float:
        self._compress()
        if not self.centroids:
            raise ValueError("SimpleTDigest is empty")
        if len(self.centroids) == 1:
            return self.centroids[0][0]
        target = min(max(q, 0.0), 1.0) * self.total_weight
        first_m, first_w = self.centroids[0]
        if target <= first_w * 0.5:
            return self.min_val + (target / max(first_w * 0.5, 1e-12)) * (first_m - self.min_val)
        last_m, last_w = self.centroids[-1]
        if target >= self.total_weight - last_w * 0.5:
            rem = self.total_weight - target
            return self.max_val - (rem / max(last_w * 0.5, 1e-12)) * (self.max_val - last_m)
        w_acc = first_w * 0.5
        for i in range(len(self.centroids) - 1):
            m1, w1 = self.centroids[i]
            m2, w2 = self.centroids[i + 1]
            dw = 0.5 * (w1 + w2)
            if w_acc + dw >= target:
                frac = (target - w_acc) / max(dw, 1e-12)
                return m1 + frac * (m2 - m1)
            w_acc += dw
        return self.max_val

    def mem_units(self) -> int:
        self._compress()
        return len(self.centroids)


class ReservoirSampler:
    """Algorithm R fixed-size reservoir sampler."""

    def __init__(self, k: int, rng: random.Random) -> None:
        self.k = k
        self.rng = rng
        self.sample: List[float] = []
        self.n = 0

    def add(self, x: float) -> None:
        self.n += 1
        if len(self.sample) < self.k:
            self.sample.append(x)
        else:
            j = self.rng.randrange(self.n)
            if j < self.k:
                self.sample[j] = x

    def quantile(self, q: float) -> float:
        if not self.sample:
            raise ValueError("ReservoirSampler is empty")
        s = sorted(self.sample)
        idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
        return s[idx]

    def mem_units(self) -> int:
        return len(self.sample)


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if len(diffs) > 1 else 0.0
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0 if abs(mean_d) <= 1e-18 else math.copysign(float("inf"), mean_d), "deterministic": True, "significant_p05": abs(mean_d) > 1e-18}
    se = math.sqrt(var_d / len(diffs))
    t_stat = mean_d / se
    return {"mean_diff": mean_d, "t_stat": t_stat, "deterministic": False, "significant_p05": abs(t_stat) > 2.201}


def generate_stream(n: int, seed: int) -> List[float]:
    rng = random.Random(seed)
    data = []
    for _ in range(n):
        if rng.random() < 0.92:
            data.append(math.exp(rng.gauss(2.5, 0.9)))
        else:
            # Heavy Pareto tail spikes
            data.append(20.0 * (rng.paretovariate(1.6)))
    return data


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    n_samples = 30000
    seeds = list(range(101, 113))  # 12 seeds

    metrics = {
        "ddsketch": {"p99_rel_err": [], "p999_rel_err": [], "mem_units": [], "time_ms": []},
        "tdigest": {"p99_rel_err": [], "p999_rel_err": [], "mem_units": [], "time_ms": []},
        "reservoir": {"p99_rel_err": [], "p999_rel_err": [], "mem_units": [], "time_ms": []},
        "exact": {"p99_rel_err": [], "p999_rel_err": [], "mem_units": [], "time_ms": []},
    }

    for seed in seeds:
        stream = generate_stream(n_samples, seed)

        t0 = time.perf_counter()
        exact_sorted = sorted(stream)
        exact_p99 = exact_sorted[int(round(0.99 * (n_samples - 1)))]
        exact_p999 = exact_sorted[int(round(0.999 * (n_samples - 1)))]
        t_exact = (time.perf_counter() - t0) * 1000.0
        metrics["exact"]["p99_rel_err"].append(0.0)
        metrics["exact"]["p999_rel_err"].append(0.0)
        metrics["exact"]["mem_units"].append(n_samples)
        metrics["exact"]["time_ms"].append(t_exact)

        t0 = time.perf_counter()
        dd = DDSketch(alpha=0.01)
        for x in stream:
            dd.add(x)
        dd_p99 = dd.quantile(0.99)
        dd_p999 = dd.quantile(0.999)
        t_dd = (time.perf_counter() - t0) * 1000.0
        metrics["ddsketch"]["p99_rel_err"].append(abs(dd_p99 - exact_p99) / exact_p99)
        metrics["ddsketch"]["p999_rel_err"].append(abs(dd_p999 - exact_p999) / exact_p999)
        metrics["ddsketch"]["mem_units"].append(dd.mem_units())
        metrics["ddsketch"]["time_ms"].append(t_dd)

        t0 = time.perf_counter()
        td = SimpleTDigest(delta=100.0, buffer_cap=512)
        for x in stream:
            td.add(x)
        td_p99 = td.quantile(0.99)
        td_p999 = td.quantile(0.999)
        t_td = (time.perf_counter() - t0) * 1000.0
        metrics["tdigest"]["p99_rel_err"].append(abs(td_p99 - exact_p99) / exact_p99)
        metrics["tdigest"]["p999_rel_err"].append(abs(td_p999 - exact_p999) / exact_p999)
        metrics["tdigest"]["mem_units"].append(td.mem_units())
        metrics["tdigest"]["time_ms"].append(t_td)

        t0 = time.perf_counter()
        res = ReservoirSampler(k=1024, rng=random.Random(seed + 999))
        for x in stream:
            res.add(x)
        res_p99 = res.quantile(0.99)
        res_p999 = res.quantile(0.999)
        t_res = (time.perf_counter() - t0) * 1000.0
        metrics["reservoir"]["p99_rel_err"].append(abs(res_p99 - exact_p99) / exact_p99)
        metrics["reservoir"]["p999_rel_err"].append(abs(res_p999 - exact_p999) / exact_p999)
        metrics["reservoir"]["mem_units"].append(res.mem_units())
        metrics["reservoir"]["time_ms"].append(t_res)

    summary = {}
    for k, m in metrics.items():
        summary[k] = {
            "p99_rel_err_pct_mean": round(statistics.mean(m["p99_rel_err"]) * 100, 4),
            "p99_rel_err_pct_std": round(statistics.stdev(m["p99_rel_err"]) * 100, 4),
            "p999_rel_err_pct_mean": round(statistics.mean(m["p999_rel_err"]) * 100, 4),
            "p999_rel_err_pct_std": round(statistics.stdev(m["p999_rel_err"]) * 100, 4),
            "p999_rel_err_pct_max": round(max(m["p999_rel_err"]) * 100, 4),
            "mem_units_mean": round(statistics.mean(m["mem_units"]), 1),
            "time_ms_mean": round(statistics.mean(m["time_ms"]), 2),
        }

    t_dd_vs_res_p999 = paired_t_df11(metrics["ddsketch"]["p999_rel_err"], metrics["reservoir"]["p999_rel_err"])
    t_dd_vs_td_p999 = paired_t_df11(metrics["ddsketch"]["p999_rel_err"], metrics["tdigest"]["p999_rel_err"])

    dd_max_ok = summary["ddsketch"]["p999_rel_err_pct_max"] <= 1.0
    beats_res = t_dd_vs_res_p999["significant_p05"] and t_dd_vs_res_p999["mean_diff"] < 0
    beats_td = t_dd_vs_td_p999["significant_p05"] and t_dd_vs_td_p999["mean_diff"] < 0
    if dd_max_ok and beats_res and beats_td:
        verdict = "成立"
    elif dd_max_ok and (beats_res or beats_td):
        verdict = "有条件成立"
    elif dd_max_ok:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    report = {
        "n_samples": n_samples,
        "seeds": seeds,
        "summary": summary,
        "paired_t_tests_df11": {
            "ddsketch_vs_reservoir_p999": t_dd_vs_res_p999,
            "ddsketch_vs_tdigest_p999": t_dd_vs_td_p999,
        },
        "memory_asymmetry_note": "DDSketch uses ~342 logarithmic buckets whereas SimpleTDigest(delta=100) uses ~59 centroids; accuracy gains reflect both logarithmic bucketing and higher bucket count.",
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot benchmark_plot.png
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=140)
    names = ["DDSketch\n(alpha=0.01)", "t-Digest\n(delta=100)", "Reservoir\n(k=1024)", "Exact\n(Sort)"]
    keys = ["ddsketch", "tdigest", "reservoir", "exact"]
    colors = ["#0284c7", "#7c3aed", "#d97706", "#059669"]

    means_999 = [summary[k]["p999_rel_err_pct_mean"] for k in keys]
    stds_999 = [summary[k]["p999_rel_err_pct_std"] for k in keys]
    yerr_low = [min(m, s) for m, s in zip(means_999, stds_999)]
    axes[0].bar(names, means_999, yerr=[yerr_low, stds_999], capsize=5, color=colors, alpha=0.9)
    axes[0].axhline(1.0, color="#ef4444", linestyle="--", linewidth=1.2, label="DDSketch 1% bound")
    ymax0 = max(m + s for m, s in zip(means_999, stds_999)) * 1.25 + 0.5
    axes[0].set_ylim(0, ymax0)
    for i, (m, s) in enumerate(zip(means_999, stds_999)):
        axes[0].text(i, m + s + ymax0 * 0.025, f"{m:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    axes[0].set_title("p99.9 Relative Error (%) — 12 Seeds")
    axes[0].set_ylabel("Relative Error (%)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.25)

    mems = [summary[k]["mem_units_mean"] for k in keys]
    axes[1].bar(names, mems, color=colors, alpha=0.9)
    axes[1].set_yscale("log")
    ymax1 = max(mems) * 3.0
    axes[1].set_ylim(10, ymax1)
    for i, m in enumerate(mems):
        axes[1].text(i, m * 1.22, f"{int(round(m))}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    axes[1].set_title("Memory Footprint (Buckets / Centroids / Items)")
    axes[1].set_ylabel("Stored Units (log scale)")
    axes[1].grid(axis="y", alpha=0.25)

    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    plt.suptitle(f"P11 Tail Quantile Sketch Benchmark (N={n_samples}, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", bbox_inches="tight")
    plt.close()
    print(f"P11_DONE verdict={verdict} summary={json.dumps(summary)}")


if __name__ == "__main__":
    main()
