#!/usr/bin/env python3
"""Exploratory R&D Lab: Vose's Alias Method vs Binary Inverse-CDF, Linear CDF Scan & Rejection Sampling."""
from __future__ import annotations
import bisect, json, math, random, time
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8101, 8113))  # 12 seeds
T_CRIT_DF11 = 2.201

def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def mean_std(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / max(1, len(vals) - 1)
    return m, math.sqrt(v)

# --- 4 Discrete Samplers ---
def build_vose_alias(weights: List[float]) -> Tuple[List[float], List[int]]:
    n = len(weights)
    total = sum(weights)
    scaled = [w * n / total for w in weights]
    prob = [0.0] * n
    alias = [0] * n
    small = [i for i, p in enumerate(scaled) if p < 1.0]
    large = [i for i, p in enumerate(scaled) if p >= 1.0]
    while small and large:
        s = small.pop()
        l = large.pop()
        prob[s] = scaled[s]
        alias[s] = l
        scaled[l] = (scaled[l] + scaled[s]) - 1.0
        if scaled[l] < 1.0:
            small.append(l)
        else:
            large.append(l)
    for g in large:
        prob[g] = 1.0
    for s in small:
        prob[s] = 1.0
    return prob, alias

def sample_vose(prob: List[float], alias: List[int], n_draws: int, rng: random.Random) -> List[int]:
    k = len(prob)
    rand = rng.random
    out = [0] * n_draws
    for i in range(n_draws):
        u = rand() * k
        idx = int(u)
        if idx == k:
            idx = k - 1
        out[i] = idx if (u - idx) < prob[idx] else alias[idx]
    return out

def build_cdf(weights: List[float]) -> List[float]:
    total = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / total
        cdf.append(acc)
    cdf[-1] = 1.0
    return cdf

def sample_binary_cdf(cdf: List[float], n_draws: int, rng: random.Random) -> List[int]:
    rand = rng.random
    bis = bisect.bisect_left
    k_last = len(cdf) - 1
    out = [0] * n_draws
    for i in range(n_draws):
        idx = bis(cdf, rand())
        out[i] = idx if idx <= k_last else k_last
    return out

def sample_linear_cdf(cdf: List[float], n_draws: int, rng: random.Random) -> List[int]:
    rand = rng.random
    k_last = len(cdf) - 1
    out = [0] * n_draws
    for i in range(n_draws):
        u = rand()
        idx = 0
        while idx < k_last and u > cdf[idx]:
            idx += 1
        out[i] = idx
    return out

def sample_rejection(weights: List[float], n_draws: int, rng: random.Random) -> List[int]:
    k = len(weights)
    max_w = max(weights)
    rand = rng.random
    out = [0] * n_draws
    for i in range(n_draws):
        while True:
            idx = int(rand() * k)
            if idx == k:
                idx = k - 1
            if rand() * max_w <= weights[idx]:
                out[i] = idx
                break
    return out

def verify_distribution_correctness() -> Dict[str, float]:
    weights = [1.0 / ((i + 1) ** 1.1) for i in range(16)]
    total = sum(weights)
    exact = [w / total for w in weights]
    n = 40000
    rng = random.Random(42)
    prob, alias = build_vose_alias(weights)
    cdf = build_cdf(weights)
    tv = {}
    for name, draws in [
        ("vose_alias", sample_vose(prob, alias, n, rng)),
        ("binary_cdf", sample_binary_cdf(cdf, n, rng)),
        ("linear_cdf", sample_linear_cdf(cdf, n, rng)),
        ("rejection", sample_rejection(weights, n, rng)),
    ]:
        counts = [0] * len(weights)
        for d in draws:
            counts[d] += 1
        l1 = 0.5 * sum(abs(counts[i] / n - exact[i]) for i in range(len(weights)))
        assert l1 < 0.025, f"{name} TV distance too large: {l1}"
        tv[name] = round(l1, 5)
    return tv

def run_regime(regime: str, seed: int) -> Dict[str, float]:
    rng_w = random.Random(seed)
    res: Dict[str, float] = {}
    if regime == "A_static_zipf_K256":
        k, n_draws = 256, 20000
        weights = [(1.0 / ((i + 1) ** 1.15)) * (0.9 + 0.2 * rng_w.random()) for i in range(k)]
        # Vose
        t0 = time.perf_counter()
        p, a = build_vose_alias(weights)
        sample_vose(p, a, n_draws, random.Random(seed + 1))
        res["vose_alias"] = (time.perf_counter() - t0) * 1000.0
        # Binary CDF
        t0 = time.perf_counter()
        cdf = build_cdf(weights)
        sample_binary_cdf(cdf, n_draws, random.Random(seed + 1))
        res["binary_cdf"] = (time.perf_counter() - t0) * 1000.0
        # Linear CDF
        t0 = time.perf_counter()
        cdf = build_cdf(weights)
        sample_linear_cdf(cdf, n_draws, random.Random(seed + 1))
        res["linear_cdf"] = (time.perf_counter() - t0) * 1000.0
        # Rejection
        t0 = time.perf_counter()
        sample_rejection(weights, n_draws, random.Random(seed + 1))
        res["rejection"] = (time.perf_counter() - t0) * 1000.0
    elif regime == "B_static_near_uniform_K8":
        k, n_draws = 8, 20000
        weights = [0.8 + 0.4 * rng_w.random() for _ in range(k)]
        t0 = time.perf_counter()
        p, a = build_vose_alias(weights)
        sample_vose(p, a, n_draws, random.Random(seed + 2))
        res["vose_alias"] = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        cdf = build_cdf(weights)
        sample_binary_cdf(cdf, n_draws, random.Random(seed + 2))
        res["binary_cdf"] = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        cdf = build_cdf(weights)
        sample_linear_cdf(cdf, n_draws, random.Random(seed + 2))
        res["linear_cdf"] = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        sample_rejection(weights, n_draws, random.Random(seed + 2))
        res["rejection"] = (time.perf_counter() - t0) * 1000.0
    else:  # C_dynamic_rebuild_K256: 120 mutations, 15 draws per mutation (mildly skewed weights)
        k, n_mut, draws_per = 256, 120, 15
        w_seq = [[0.5 + rng_w.random() for _ in range(k)] for _ in range(n_mut)]
        t0 = time.perf_counter()
        r = random.Random(seed + 3)
        for w in w_seq:
            p, a = build_vose_alias(w)
            sample_vose(p, a, draws_per, r)
        res["vose_alias"] = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        r = random.Random(seed + 3)
        for w in w_seq:
            cdf = build_cdf(w)
            sample_binary_cdf(cdf, draws_per, r)
        res["binary_cdf"] = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        r = random.Random(seed + 3)
        for w in w_seq:
            cdf = build_cdf(w)
            sample_linear_cdf(cdf, draws_per, r)
        res["linear_cdf"] = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        r = random.Random(seed + 3)
        for w in w_seq:
            sample_rejection(w, draws_per, r)
        res["rejection"] = (time.perf_counter() - t0) * 1000.0
    return res

def main() -> None:
    tv_check = verify_distribution_correctness()
    regimes = ["A_static_zipf_K256", "B_static_near_uniform_K8", "C_dynamic_rebuild_K256"]
    methods = ["vose_alias", "binary_cdf", "linear_cdf", "rejection"]
    raw: Dict[str, Dict[str, List[float]]] = {r: {m: [] for m in methods} for r in regimes}
    for r in regimes:
        for s in SEEDS:
            out = run_regime(r, s)
            for m in methods:
                raw[r][m].append(out[m])

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {}
        ttests[r] = {}
        for m in methods:
            mu, sd = mean_std(raw[r][m])
            summary[r][m] = {"mean_ms": round(mu, 3), "std_ms": round(sd, 3)}
        for b in ["binary_cdf", "linear_cdf", "rejection"]:
            ttests[r][f"vose_vs_{b}"] = paired_t_df11(raw[r]["vose_alias"], raw[r][b])

    # Determine honest verdict
    a_beats_all = all(
        ttests["A_static_zipf_K256"][f"vose_vs_{b}"]["significant"]
        and ttests["A_static_zipf_K256"][f"vose_vs_{b}"]["mean_diff"] < 0
        for b in ["binary_cdf", "linear_cdf", "rejection"]
    )
    c_loses_any = any(
        ttests["C_dynamic_rebuild_K256"][f"vose_vs_{b}"]["significant"]
        and ttests["C_dynamic_rebuild_K256"][f"vose_vs_{b}"]["mean_diff"] > 0
        for b in ["binary_cdf", "linear_cdf", "rejection"]
    )
    if a_beats_all and c_loses_any:
        verdict = "有条件成立"
    elif a_beats_all:
        verdict = "成立"
    else:
        verdict = "部分成立"

    results = {
        "project": "vose-alias-vs-inverse-cdf-rejection-discrete-lab--gem81d6--p11",
        "seeds": SEEDS,
        "tv_correctness_check": tv_check,
        "summary_ms": summary,
        "paired_t_tests_df11": ttests,
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), dpi=150)
    titles = [
        "Regime A: Static Zipf (K=256, N=20k)",
        "Regime B: Static Near-Uniform (K=8, N=20k)",
        "Regime C: Dynamic Rebuilds (K=256, 120x15)",
    ]
    labels = ["Vose Alias", "Binary CDF", "Linear CDF", "Rejection"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    for ax, r, title in zip(axes, regimes, titles):
        means = [summary[r][m]["mean_ms"] for m in methods]
        stds = [summary[r][m]["std_ms"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        top = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top * 1.24)
        for bar, mu, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, mu + sd + top * 0.03,
                    f"{mu:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel("Wall-Clock Time (ms, lower is better)", fontsize=8.5)
        ax.tick_params(axis="x", labelsize=8.5, rotation=15)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
    fig.suptitle(f"Discrete Distribution Samplers (12 Seeds, Paired t df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P11_DONE verdict={VERDICT_EN[verdict]} A={summary['A_static_zipf_K256']} C={summary['C_dynamic_rebuild_K256']}")

if __name__ == "__main__":
    main()
