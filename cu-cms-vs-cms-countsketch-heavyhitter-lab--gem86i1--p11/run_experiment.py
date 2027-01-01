#!/usr/bin/env python3
"""P11 Exploratory R&D Lab: Conservative-Update CMS (CU-CMS) vs Standard CMS & Count-Sketch.

Hypothesis: Under equal memory budget (d=4 rows, w=256 counters), Conservative-Update CMS
reduces point-query L1 relative error by >=30% over Standard CMS on skewed Zipfian streams
(Zipf 1.2 and Zipf 0.8), AND holds its advantage on Turnstile signed-decrement streams.
Failure criterion: Fails on Turnstile signed-decrement streams (CU-CMS loses unbiasedness
and produces severe underestimation / catastrophic error when decrements occur), yielding
honest verdict '有条件成立'.
"""
import json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))  # 12 seeds, df=11, t_crit=2.201
D, W = 4, 256
T_CRIT = 2.201


def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / (n - 1)
    if var <= 0.0:
        return 0.0 if mean == 0.0 else (1e6 if mean > 0 else -1e6)
    return mean / math.sqrt(var / n)


def make_hashes(rng, d, w):
    P = 2147483647
    params = []
    for _ in range(d):
        a = rng.randint(1, P - 1)
        b = rng.randint(0, P - 1)
        sa = rng.randint(1, P - 1)
        sb = rng.randint(0, P - 1)
        params.append((a, b, sa, sb, P, w))
    return params


def h_idx(key, p):
    a, b, _, _, P, w = p
    return ((a * key + b) % P) % w


def h_sign(key, p):
    _, _, sa, sb, P, _ = p
    return 1 if (((sa * key + sb) % P) & 1) == 0 else -1


def run_regime(regime, seed):
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)
    hashes = make_hashes(rng, D, W)

    N_KEYS = 2000
    N_EVENTS = 12000

    if regime == "zipf_1.2":
        ranks = np.arange(1, N_KEYS + 1, dtype=float)
        probs = ranks ** (-1.2)
        probs /= probs.sum()
        keys = np_rng.choice(N_KEYS, size=N_EVENTS, p=probs)
        stream = [(int(k), 1) for k in keys]
    elif regime == "zipf_0.8":
        ranks = np.arange(1, N_KEYS + 1, dtype=float)
        probs = ranks ** (-0.8)
        probs /= probs.sum()
        keys = np_rng.choice(N_KEYS, size=N_EVENTS, p=probs)
        stream = [(int(k), 1) for k in keys]
    elif regime == "turnstile_signed":
        ranks = np.arange(1, N_KEYS + 1, dtype=float)
        probs = ranks ** (-1.1)
        probs /= probs.sum()
        keys = np_rng.choice(N_KEYS, size=N_EVENTS, p=probs)
        stream = [(int(k), 1) for k in keys]
        cancel_idx = np_rng.choice(N_EVENTS, size=int(N_EVENTS * 0.6), replace=False)
        for idx in cancel_idx:
            stream.append((int(keys[idx]), -1))
    else:
        raise ValueError(regime)

    true_cnt = {}
    cms = [[0] * W for _ in range(D)]
    cucms = [[0] * W for _ in range(D)]
    cs = [[0] * W for _ in range(D)]

    for k, delta in stream:
        true_cnt[k] = true_cnt.get(k, 0) + delta
        idxs = [h_idx(k, hashes[r]) for r in range(D)]
        for r in range(D):
            cms[r][idxs[r]] += delta
        if delta > 0:
            m = min(cucms[r][idxs[r]] for r in range(D))
            target = m + delta
            for r in range(D):
                if cucms[r][idxs[r]] < target:
                    cucms[r][idxs[r]] = target
        else:
            for r in range(D):
                cucms[r][idxs[r]] += delta
        for r in range(D):
            cs[r][idxs[r]] += h_sign(k, hashes[r]) * delta

    # Evaluate L1 error over top-100 heavy keys + 100 random tail keys
    ranked_keys = sorted(true_cnt.keys(), key=lambda x: -abs(true_cnt[x]))
    heavy_keys = ranked_keys[:100]
    tail_pool = ranked_keys[100:]
    tail_keys = rng.sample(tail_pool, min(100, len(tail_pool)))
    eval_keys = heavy_keys + tail_keys
    total_mass = sum(abs(true_cnt[k]) for k in eval_keys) or 1

    err_cms, err_cu, err_cs = 0.0, 0.0, 0.0
    for k in eval_keys:
        idxs = [h_idx(k, hashes[r]) for r in range(D)]
        est_cms = min(cms[r][idxs[r]] for r in range(D))
        est_cu = min(cucms[r][idxs[r]] for r in range(D))
        vals_cs = sorted(h_sign(k, hashes[r]) * cs[r][idxs[r]] for r in range(D))
        est_cs = 0.5 * (vals_cs[D // 2 - 1] + vals_cs[D // 2])
        t = true_cnt[k]
        err_cms += abs(est_cms - t)
        err_cu += abs(est_cu - t)
        err_cs += abs(est_cs - t)

    return {
        "cms_l1_rel": err_cms / total_mass,
        "cucms_l1_rel": err_cu / total_mass,
        "cs_l1_rel": err_cs / total_mass,
    }


def main():
    out_dir = Path(__file__).resolve().parent
    regimes = ["zipf_1.2", "zipf_0.8", "turnstile_signed"]
    summary = {}
    for reg in regimes:
        cms_vals, cu_vals, cs_vals = [], [], []
        for s in SEEDS:
            r = run_regime(reg, s)
            cms_vals.append(r["cms_l1_rel"])
            cu_vals.append(r["cucms_l1_rel"])
            cs_vals.append(r["cs_l1_rel"])
        t_cu_vs_cms = paired_t(cms_vals, cu_vals)
        t_cu_vs_cs = paired_t(cs_vals, cu_vals)
        red_pct = (1.0 - (sum(cu_vals) / sum(cms_vals))) * 100.0
        summary[reg] = {
            "cms_mean": float(np.mean(cms_vals)), "cms_std": float(np.std(cms_vals, ddof=1)),
            "cucms_mean": float(np.mean(cu_vals)), "cucms_std": float(np.std(cu_vals, ddof=1)),
            "cs_mean": float(np.mean(cs_vals)), "cs_std": float(np.std(cs_vals, ddof=1)),
            "cu_vs_cms_reduction_pct": red_pct,
            "paired_t_cms_minus_cu": t_cu_vs_cms,
            "paired_t_cs_minus_cu": t_cu_vs_cs,
            "significant_cu_beats_cms": bool(t_cu_vs_cms > T_CRIT),
        }

    z12_ok = summary["zipf_1.2"]["cu_vs_cms_reduction_pct"] >= 30.0 and summary["zipf_1.2"]["significant_cu_beats_cms"]
    z08_ok = summary["zipf_0.8"]["cu_vs_cms_reduction_pct"] >= 30.0 and summary["zipf_0.8"]["significant_cu_beats_cms"]
    turnstile_ok = (
        summary["turnstile_signed"]["cucms_mean"] < summary["turnstile_signed"]["cms_mean"]
        and summary["turnstile_signed"]["cucms_mean"] < summary["turnstile_signed"]["cs_mean"]
    )
    verdict = "成立" if (z12_ok and z08_ok and turnstile_ok) else ("有条件成立" if (z12_ok and z08_ok and not turnstile_ok) else "部分成立")

    res = {
        "experiment": "P11 Conservative-Update CMS vs Standard CMS & Count-Sketch",
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "memory_budget": {"d": D, "w": W},
        "eval_protocol": "top-100 heavy keys + 100 random tail keys",
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "experiment_results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=140)
    x = np.arange(len(regimes))
    width = 0.25
    labels = ["Zipf 1.2\n(Insert-Only)", "Zipf 0.8\n(Insert-Only)", "Turnstile\n(60% Decrements)"]
    max_y = 0.0
    for i, (key, name, color) in enumerate([
        ("cms", "Standard CMS", "#64748b"),
        ("cucms", "Conservative-Update CMS", "#0284c7"),
        ("cs", "Count-Sketch", "#f59e0b"),
    ]):
        means = [summary[r][f"{key}_mean"] for r in regimes]
        stds = [summary[r][f"{key}_std"] for r in regimes]
        bars = ax.bar(x + (i - 1) * width, means, width, yerr=stds, capsize=3, label=name, color=color, alpha=0.9)
        for b, m, sd in zip(bars, means, stds):
            max_y = max(max_y, m + sd)
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 0.025, f"{m:.3f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("Relative L1 Point-Query Error (lower is better)")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    ax.set_title(f"CU-CMS vs Standard CMS & Count-Sketch (d={D}, w={W}, 12 seeds) | Verdict: {en_v}", fontsize=10.2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_ylim(0, max_y * 1.22)
    ax.legend(frameon=True, fontsize=8.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P11_DONE verdict={verdict}")
    for r in regimes:
        s = summary[r]
        print(f"  {r}: CMS={s['cms_mean']:.4f} CU-CMS={s['cucms_mean']:.4f} CS={s['cs_mean']:.4f} red={s['cu_vs_cms_reduction_pct']:+.1f}% t={s['paired_t_cms_minus_cu']:+.2f}")


if __name__ == "__main__":
    main()
