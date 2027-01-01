#!/usr/bin/env python3
"""Exploratory R&D (P13): Waldspurger Stride vs Lottery, Round-Robin & SJF Proportional Fairness Lab."""
from collections import deque
import json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [9731 + i for i in range(12)]
T_CRIT_DF11 = 2.201
STRIDE_CONST = 100000.0

def run_scheduler(mode, tasks, horizon, seed):
    """
    tasks: list of dicts {id, tickets, arrival, burst}
    Returns (l1_prop_err, mean_turnaround)
    """
    rng = random.Random(seed)
    rem = {t["id"]: t["burst"] for t in tasks}
    ran = {t["id"]: 0 for t in tasks}
    ideal = {t["id"]: 0.0 for t in tasks}
    finish = {}
    pass_val = {}
    rr_q = deque()
    rr_seen = set()
    task_by_id = {t['id']: t for t in tasks}

    for tick in range(horizon):
        active = [t for t in tasks if t["arrival"] <= tick and rem[t["id"]] > 0]
        if not active:
            continue
        tot_w = sum(t["tickets"] for t in active)
        for t in active:
            ideal[t["id"]] += t["tickets"] / tot_w
            if t["id"] not in pass_val:
                min_p = min(pass_val.values()) if pass_val else 0.0
                pass_val[t["id"]] = min_p

        if mode == "Stride":
            chosen = min(active, key=lambda t: (pass_val[t["id"]], t["id"]))
            pass_val[chosen["id"]] += STRIDE_CONST / chosen["tickets"]
        elif mode == "Lottery":
            pick = rng.uniform(0, tot_w)
            acc = 0.0
            chosen = active[-1]
            for t in active:
                acc += t["tickets"]
                if pick <= acc:
                    chosen = t
                    break
        elif mode == "Round-Robin":
            for t in active:
                if t["id"] not in rr_seen:
                    rr_seen.add(t["id"])
                    rr_q.append(t["id"])
            while rr_q and rem[rr_q[0]] <= 0:
                rr_q.popleft()
            cid_rr = rr_q.popleft()
            chosen = task_by_id[cid_rr]
        elif mode == "SJF":
            chosen = min(active, key=lambda t: (rem[t["id"]], t["id"]))
        else:
            raise ValueError(mode)

        cid = chosen["id"]
        ran[cid] += 1
        rem[cid] -= 1
        if rem[cid] == 0:
            finish[cid] = tick + 1
        elif mode == "Round-Robin":
            rr_q.append(cid)

    # L1 proportional allocation error normalized by total ticks executed
    total_ran = max(1, sum(ran.values()))
    l1_err = sum(abs(ran[t["id"]] - ideal[t["id"]]) for t in tasks) / total_ran
    # Mean turnaround time (unfinished jobs bounded at horizon - arrival)
    turns = [(finish.get(t["id"], horizon) - t["arrival"]) for t in tasks]
    return l1_err, sum(turns) / len(turns)

def gen_workload(regime, seed):
    rng = random.Random(seed)
    weights = [1, 2, 4, 8, 1, 2, 4, 8]
    if regime == "R1_StaticWeights":
        # All 8 tasks arrive at t=0 with large bursts (jittered slightly)
        return [{"id": i, "tickets": weights[i], "arrival": 0, "burst": 400 + rng.randint(0, 20)} for i in range(8)], 320
    elif regime == "R2_DynamicArrivals":
        # Staggered arrivals & varying bursts
        tasks = []
        for i in range(8):
            arr = 0 if i < 4 else rng.randint(20, 120)
            burst = rng.randint(60, 220)
            tasks.append({"id": i, "tickets": weights[i], "arrival": arr, "burst": burst})
        return tasks, 320
    elif regime == "R3_ShortInteractiveMix":
        # 5 short interactive jobs (burst 6..15, low tickets) + 3 heavy CPU jobs (burst 120..160, high tickets)
        tasks = []
        for i in range(5):
            tasks.append({"id": i, "tickets": 1, "arrival": rng.randint(0, 20), "burst": rng.randint(6, 15)})
        for i in range(5, 8):
            tasks.append({"id": i, "tickets": 8, "arrival": 0, "burst": rng.randint(120, 160)})
        return tasks, 480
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
    algos = ["Stride", "Lottery", "Round-Robin", "SJF"]
    regimes = ["R1_StaticWeights", "R2_DynamicArrivals", "R3_ShortInteractiveMix"]
    raw_err = {r: {a: [] for a in algos} for r in regimes}
    raw_tat = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            tasks, horizon = gen_workload(r, s)
            for a in algos:
                err, tat = run_scheduler(a, tasks, horizon, s * 17 + 3)
                raw_err[r][a].append(err)
                raw_tat[r][a].append(tat)

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {
            a: {
                "l1_err_mean": float(np.mean(raw_err[r][a])),
                "l1_err_std": float(np.std(raw_err[r][a], ddof=1)),
                "tat_mean": float(np.mean(raw_tat[r][a])),
                "tat_std": float(np.std(raw_tat[r][a], ddof=1)),
            } for a in algos
        }
        ttests[r] = {}
        for base in ("Lottery", "Round-Robin", "SJF"):
            md, ts = paired_t(raw_err[r][base], raw_err[r]["Stride"])
            ttests[r][f"Stride_lower_err_vs_{base}"] = {
                "mean_err_reduction": md,
                "t_stat": (999.0 if math.isinf(ts) and ts > 0 else (-999.0 if math.isinf(ts) else ts)),
                "deterministic": bool(math.isinf(ts)),
                "sig_better": bool(ts > T_CRIT_DF11),
                "sig_worse": bool(ts < -T_CRIT_DF11),
            }
        md_tat, ts_tat = paired_t(raw_tat[r]["SJF"], raw_tat[r]["Stride"])
        ttests[r]["Stride_lower_tat_vs_SJF"] = {
            "mean_tat_reduction": md_tat,
            "t_stat": (999.0 if math.isinf(ts_tat) and ts_tat > 0 else (-999.0 if math.isinf(ts_tat) else ts_tat)),
            "deterministic": bool(math.isinf(ts_tat)),
            "sig_better": bool(ts_tat > T_CRIT_DF11),
            "sig_worse": bool(ts_tat < -T_CRIT_DF11),
        }

    c1 = all(ttests["R1_StaticWeights"][f"Stride_lower_err_vs_{b}"]["sig_better"] for b in ("Lottery", "Round-Robin", "SJF"))
    c2 = all(ttests["R2_DynamicArrivals"][f"Stride_lower_err_vs_{b}"]["sig_better"] for b in ("Lottery", "Round-Robin", "SJF"))
    c3_tat = ttests["R3_ShortInteractiveMix"]["Stride_lower_tat_vs_SJF"]["sig_better"]
    if c1 and c2 and c3_tat:
        verdict = "成立"
    elif c1 and c2 and not c3_tat:
        verdict = "有条件成立"
    elif c1 or c2:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "stride-sched-vs-lottery-rr-sjf-fairness-lab--gem97u3--p13",
        "seeds": SEEDS,
        "verdict": verdict,
        "checks": {"R1_Stride_beats_all_err": c1, "R2_Stride_beats_all_err": c2, "R3_Stride_beats_SJF_tat": c3_tat},
        "summary": summary,
        "ttests": ttests,
    }
    base_dir = Path(__file__).parent
    (base_dir / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    colors = {"Stride": "#2563eb", "Lottery": "#f97316", "Round-Robin": "#16a34a", "SJF": "#dc2626"}
    # Panel 1 & 2: L1 proportional error; Panel 3: R3 Mean Turnaround Time
    for ax, r, title in [
        (axes[0], "R1_StaticWeights", "R1: Static Weights (L1 Error)"),
        (axes[1], "R2_DynamicArrivals", "R2: Dynamic Arrivals (L1 Error)"),
    ]:
        means = [summary[r][a]["l1_err_mean"] * 100 for a in algos]
        stds = [summary[r][a]["l1_err_std"] * 100 for a in algos]
        bars = ax.bar(algos, means, yerr=stds, capsize=4, color=[colors[a] for a in algos], alpha=0.9, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("L1 Proportional Error (%)", fontsize=9.5)
        ax.set_ylim(0, max(means) * 1.25 + 3)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, m + max(stds) + 0.8, f"{m:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax = axes[2]
    r = "R3_ShortInteractiveMix"
    means = [summary[r][a]["tat_mean"] for a in algos]
    stds = [summary[r][a]["tat_std"] for a in algos]
    bars = ax.bar(algos, means, yerr=stds, capsize=4, color=[colors[a] for a in algos], alpha=0.9, edgecolor="#1e293b")
    ax.set_title("R3: Interactive Mix (Turnaround)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Mean Turnaround Time (ticks)", fontsize=9.5)
    ax.set_ylim(0, max(means) * 1.25 + 5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    for b, m in zip(bars, means):
        ax.text(b.get_x() + b.get_width() / 2, m + max(stds) + 3.0, f"{m:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"Stride vs Lottery / Round-Robin / SJF Scheduling (12 Seeds) | Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13_DONE verdict={verdict} R1_err(Stride={summary['R1_StaticWeights']['Stride']['l1_err_mean']*100:.2f}%,Lottery={summary['R1_StaticWeights']['Lottery']['l1_err_mean']*100:.2f}%) R2_err(Stride={summary['R2_DynamicArrivals']['Stride']['l1_err_mean']*100:.2f}%,Lottery={summary['R2_DynamicArrivals']['Lottery']['l1_err_mean']*100:.2f}%) R3_tat(Stride={summary['R3_ShortInteractiveMix']['Stride']['tat_mean']:.1f},SJF={summary['R3_ShortInteractiveMix']['SJF']['tat_mean']:.1f})")

if __name__ == "__main__":
    main()
