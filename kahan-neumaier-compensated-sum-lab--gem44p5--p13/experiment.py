import json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

def make_array(regime: str, seed: int, n: int = 4096):
    rng = np.random.default_rng(seed)
    if regime == "mixed_magnitude_cancel":
        # Interleaved large cancelling spikes (+1e7, -1e7) and small drift terms -> classic Neumaier vs Kahan separator!
        arr = rng.uniform(0.1, 1.0, size=n).astype(np.float32)
        spike_mag = np.float32(rng.uniform(6e7, 1.5e8))
        for k in range(0, 64, 2):
            idx1 = k * 50 + 5
            idx2 = k * 50 + 25
            arr[idx1] = spike_mag
            arr[idx2] = -spike_mag
        return arr
    else:
        # Uniform-scale positive float32 values -> no large-jump cancellation
        return rng.uniform(0.5, 2.5, size=n).astype(np.float32)

def sum_neumaier_f32(arr: np.ndarray) -> float:
    s = np.float32(0.0)
    c = np.float32(0.0)
    for x in arr:
        t = np.float32(s + x)
        if abs(s) >= abs(x):
            c = np.float32(c + np.float32(np.float32(s - t) + x))
        else:
            c = np.float32(c + np.float32(np.float32(x - t) + s))
        s = t
    return float(np.float32(s + c))

def sum_kahan_f32(arr: np.ndarray) -> float:
    s = np.float32(0.0)
    c = np.float32(0.0)
    for x in arr:
        y = np.float32(x - c)
        t = np.float32(s + y)
        c = np.float32(np.float32(t - s) - y)
        s = t
    return float(s)

def sum_pairwise_f32(arr: np.ndarray) -> float:
    # Iterative binary-tree pairwise summation in pure float32
    cur = arr.astype(np.float32, copy=True)
    while len(cur) > 1:
        if len(cur) % 2 == 1:
            nxt = np.empty(len(cur) // 2 + 1, dtype=np.float32)
            nxt[:-1] = cur[:-1:2] + cur[1::2]
            nxt[-1] = cur[-1]
            cur = nxt
        else:
            cur = (cur[0::2] + cur[1::2]).astype(np.float32)
    return float(cur[0])

def sum_naive_f32(arr: np.ndarray) -> float:
    s = np.float32(0.0)
    for x in arr:
        s = np.float32(s + x)
    return float(s)

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    # Classic Neumaier counterexample: [1.0, 1e8, 1.0, -1e8] in float32 -> exact = 2.0
    a = np.array([1.0, 1e8, 1.0, -1e8], dtype=np.float32)
    assert abs(sum_neumaier_f32(a) - 2.0) < 1e-5
    assert abs(sum_kahan_f32(a) - 2.0) >= 0.5  # Kahan loses the 1.0 when |x| > |s|!

def main():
    run_self_test()
    seeds = list(range(4401, 4413))
    solvers = {
        "Neumaier_F32": sum_neumaier_f32,
        "Kahan_F32": sum_kahan_f32,
        "Pairwise_F32": sum_pairwise_f32,
        "Naive_F32": sum_naive_f32,
    }
    out = {"experiment": "neumaier_vs_kahan_pairwise_naive_float32_sum", "seeds": seeds, "array_len": 4096, "order_note": "Pairwise summation cancellation error depends on pair spacing/order; Neumaier achieves order-robust O(eps) compensation.", "t_crit_df11": T_CRIT_DF11, "regimes": {}}
    for reg in ["mixed_magnitude_cancel", "uniform_positive"]:
        log_err = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        for s in seeds:
            arr = make_array(reg, s, n=4096)
            exact = math.fsum(float(x) for x in arr)
            denom = abs(exact) + 1e-12
            for m, fn in solvers.items():
                est = fn(arr)
                e = abs(est - exact) / denom
                if e <= 1e-9:
                    censored[m] += 1
                    e = 1e-9
                log_err[m].append(float(np.log10(e)))
        summary = {
            m: {
                "mean_log10_rel_err": round(float(np.mean(log_err[m])), 4),
                "std_log10_rel_err": round(float(np.std(log_err[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_err["Neumaier_F32"], log_err[b]) for b in solvers if b != "Neumaier_F32"}
        out["regimes"][reg] = {"summary": summary, "paired_t_neumaier_minus_baseline": tests, "per_seed_log10_rel_err": {m: [round(x, 5) for x in log_err[m]] for m in solvers}}

    mx_t = out["regimes"]["mixed_magnitude_cancel"]["paired_t_neumaier_minus_baseline"]
    un_t = out["regimes"]["uniform_positive"]["paired_t_neumaier_minus_baseline"]
    mx_wins = sum(1 for b in mx_t if mx_t[b]["t_stat"] < -T_CRIT_DF11)
    un_wins = sum(1 for b in un_t if un_t[b]["t_stat"] < -T_CRIT_DF11)
    if mx_wins == 3 and un_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif mx_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif mx_wins >= 1 or un_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"In IEEE-754 float32 over 4096 elements, Neumaier compensated summation wins {mx_wins}/3 baselines on mixed-magnitude cancellation "
        f"(vs Kahan t={mx_t['Kahan_F32']['t_stat']}, vs Pairwise t={mx_t['Pairwise_F32']['t_stat']}) and {un_wins}/3 on uniform positive sums."
    )
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Neumaier\n(float32)", "Kahan\n(float32)", "Pairwise\n(float32)", "Naive\n(float32)"]
    for ax, reg, title in zip(axes, ["mixed_magnitude_cancel", "uniform_positive"], ["Mixed-Magnitude Cancellation (N=4096)", "Uniform Positive Scale (N=4096)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_rel_err"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_rel_err"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 Relative Error (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width()/2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
    fig.suptitle(f"P13: Neumaier vs Kahan / Pairwise / Naive Float32 Summation (12 Seeds) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P13] Verdict={verdict} ({verdict_zh}) | mixed={mx_wins}/3 | unif={un_wins}/3")
    for reg in ["mixed_magnitude_cancel", "uniform_positive"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_rel_err"], f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
