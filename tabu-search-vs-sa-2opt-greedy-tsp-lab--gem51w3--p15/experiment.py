#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 51 P15): Tabu Search vs Simulated Annealing, Multi-Start 2-Opt & Greedy on 2D TSP."""
import argparse, json, math, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5101, 5113))
T_CRIT = 2.201
EVAL_BUDGET = 45000

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def generate_cities(regime, seed, n=36):
    rng = np.random.default_rng(seed)
    if regime == "R1_Clustered_4Hubs":
        centers = np.array([[20, 20], [80, 20], [20, 80], [80, 80]], float)
        pts = np.vstack([c + rng.normal(0, 8.0, size=(n // 4, 2)) for c in centers])
    elif regime == "R2_Uniform_Square":
        pts = rng.uniform(0.0, 100.0, size=(n, 2))
    elif regime == "R3_Noisy_Ring":
        ang = np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.normal(0, 0.05, size=n)
        rad = 40.0 + rng.normal(0, 6.0, size=n)
        pts = np.column_stack([50 + rad * np.cos(ang), 50 + rad * np.sin(ang)])
    else:
        raise ValueError(regime)
    diff = pts[:, None, :] - pts[None, :, :]
    D = np.sqrt(np.sum(diff * diff, axis=2))
    return D

def tour_len(tour, D):
    n = len(tour)
    return float(sum(D[tour[i], tour[(i + 1) % n]] for i in range(n)))

def nn_tour(D, start=0):
    n = len(D); unvis = set(range(n)); unvis.remove(start)
    tour = [start]; cur = start
    while unvis:
        nxt = min(unvis, key=lambda j: D[cur, j])
        tour.append(nxt); unvis.remove(nxt); cur = nxt
    return tour

def run_greedy_nn(D, seed):
    # Best over all n starting cities
    best = min((nn_tour(D, s) for s in range(len(D))), key=lambda t: tour_len(t, D))
    return best, tour_len(best, D)

def run_tabu_search(D, seed, budget=EVAL_BUDGET, tenure=12):
    n = len(D)
    tour = nn_tour(D, seed % n)
    cur_len = tour_len(tour, D)
    best_tour = list(tour); best_len = cur_len
    tabu = {}
    evals = 0; it = 0
    while evals < budget:
        it += 1
        best_move = None; best_delta = 1e18
        for i in range(n - 1):
            a, b = tour[i], tour[i + 1]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1: continue
                c, d = tour[j], tour[(j + 1) % n]
                delta = (D[a, c] + D[b, d]) - (D[a, b] + D[c, d])
                evals += 1
                is_tabu = tabu.get((a, b), 0) > it or tabu.get((c, d), 0) > it
                # Aspiration: allow tabu move if it beats global best
                if (not is_tabu or cur_len + delta < best_len - 1e-9) and delta < best_delta:
                    best_delta = delta; best_move = (i, j, a, b, c, d)
                if evals >= budget: break
            if evals >= budget: break
        if best_move is None: break
        i, j, a, b, c, d = best_move
        tour[i + 1:j + 1] = reversed(tour[i + 1:j + 1])
        cur_len += best_delta
        tabu[(a, c)] = it + tenure; tabu[(c, a)] = it + tenure
        tabu[(b, d)] = it + tenure; tabu[(d, b)] = it + tenure
        if cur_len < best_len - 1e-9:
            best_len = cur_len; best_tour = list(tour)
    return best_tour, tour_len(best_tour, D)

def run_sim_annealing(D, seed, budget=EVAL_BUDGET):
    rng = np.random.default_rng(seed)
    n = len(D)
    tour = nn_tour(D, seed % n)
    cur_len = tour_len(tour, D)
    best_tour = list(tour); best_len = cur_len
    T0, T1 = 18.0, 0.05
    step = 0
    while step < budget:
        i = int(rng.integers(0, n - 2))
        j = int(rng.integers(i + 2, n))
        if i == 0 and j == n - 1: continue
        T = T0 * ((T1 / T0) ** (step / budget))
        step += 1
        a, b = tour[i], tour[i + 1]; c, d = tour[j], tour[(j + 1) % n]
        delta = (D[a, c] + D[b, d]) - (D[a, b] + D[c, d])
        if delta < 0 or rng.random() < math.exp(-delta / max(T, 1e-9)):
            tour[i + 1:j + 1] = reversed(tour[i + 1:j + 1])
            cur_len += delta
            if cur_len < best_len - 1e-9:
                best_len = cur_len; best_tour = list(tour)
    return best_tour, tour_len(best_tour, D)

def run_multistart_2opt(D, seed, budget=EVAL_BUDGET):
    rng = np.random.default_rng(seed)
    n = len(D)
    best_tour = None; best_len = 1e18
    evals = 0; restart = 0
    while evals < budget:
        tour = nn_tour(D, (seed + restart) % n) if restart < n else rng.permutation(n).tolist()
        restart += 1
        improved = True
        while improved and evals < budget:
            improved = False
            for i in range(n - 1):
                a, b = tour[i], tour[i + 1]
                for j in range(i + 2, n):
                    if i == 0 and j == n - 1: continue
                    c, d = tour[j], tour[(j + 1) % n]
                    evals += 1
                    if (D[a, c] + D[b, d]) < (D[a, b] + D[c, d]) - 1e-9:
                        tour[i + 1:j + 1] = reversed(tour[i + 1:j + 1])
                        improved = True; break
                    if evals >= budget: break
                if improved or evals >= budget: break
        L = tour_len(tour, D)
        if L < best_len:
            best_len = L; best_tour = list(tour)
    return best_tour, best_len

def run_all():
    regimes = ["R1_Clustered_4Hubs", "R2_Uniform_Square", "R3_Noisy_Ring"]
    methods = {"Tabu-Search": run_tabu_search, "Sim-Anneal": run_sim_annealing, "MultiStart-2Opt": run_multistart_2opt, "Greedy-NN": run_greedy_nn}
    summary = {}
    for reg in regimes:
        per_m = {m: {"len": [], "ms": []} for m in methods}
        for s in SEEDS:
            D = generate_cities(reg, s)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                tour, L = fn(D, s)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert sorted(tour) == list(range(len(D))), f"Invalid TSP tour in {m}"
                per_m[m]["len"].append(L); per_m[m]["ms"].append(dt_ms)
        summary[reg] = {m: {"mean_len": round(float(np.mean(v["len"])), 2), "std_len": round(float(np.std(v["len"], ddof=1)), 2), "mean_ms": round(float(np.mean(v["ms"])), 2), "raw": v["len"]} for m, v in per_m.items()}
        summary[reg]["t_tabu_vs_sa"] = round(paired_t(per_m["Tabu-Search"]["len"], per_m["Sim-Anneal"]["len"]), 3)
        summary[reg]["t_tabu_vs_ms2opt"] = round(paired_t(per_m["Tabu-Search"]["len"], per_m["MultiStart-2Opt"]["len"]), 3)
        summary[reg]["t_tabu_vs_nn"] = round(paired_t(per_m["Tabu-Search"]["len"], per_m["Greedy-NN"]["len"]), 3)

    r1, r2, r3 = summary["R1_Clustered_4Hubs"], summary["R2_Uniform_Square"], summary["R3_Noisy_Ring"]
    r1_beats_sa = r1["t_tabu_vs_sa"] < -T_CRIT
    r1_beats_ms = r1["t_tabu_vs_ms2opt"] < -T_CRIT
    r2_beats_sa = r2["t_tabu_vs_sa"] < -T_CRIT
    r2_beats_ms = r2["t_tabu_vs_ms2opt"] < -T_CRIT
    r1_beats_nn = r1["t_tabu_vs_nn"] < -T_CRIT
    if (r1_beats_sa and r1_beats_ms) or (r2_beats_sa and r2_beats_ms):
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_beats_nn and (r1_beats_sa or r2_beats_sa or r1_beats_ms or r2_beats_ms):
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {"project": "tabu-search-vs-sa-2opt-greedy-tsp-lab--gem51w3--p15", "seeds": SEEDS, "df": 11, "t_crit_95": T_CRIT, "eval_budget": EVAL_BUDGET, "verdict": verdict, "floor_censored_count": 0, "checks": {"r1_beats_sa": r1_beats_sa, "r1_beats_ms": r1_beats_ms, "r2_beats_sa": r2_beats_sa, "r2_beats_ms": r2_beats_ms, "r1_beats_nn": r1_beats_nn}, "regimes": clean}
    base = os.path.dirname(os.path.abspath(__file__))
    json.dump(out, open(os.path.join(base, "results.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    m_names = list(methods.keys())
    for ax, reg in zip(axes, regimes):
        vals = [clean[reg][m]["mean_len"] for m in m_names]
        errs = [clean[reg][m]["std_len"] for m in m_names]
        bars = ax.bar(range(4), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(4)); ax.set_xticklabels(["Tabu\nSearch", "Sim-\nAnneal", "MultiStart\n2-Opt", "Greedy-\nNN"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold"); ax.set_ylabel("Tour Length"); ax.grid(axis="y", alpha=0.3)
        ymin = min(vals) * 0.88; ymax = max(vals[i] + errs[i] for i in range(4)) * 1.12
        ax.set_ylim(ymin, ymax)
        for b, v in zip(bars, vals): ax.text(b.get_x()+b.get_width()/2, b.get_height()+(ymax-ymin)*0.02, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 51 P15: Tabu Search vs SA, Multi-Start 2-Opt & Greedy TSP — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92]); plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140); plt.close(fig)
    print("P15:", verdict, out["checks"])
    for reg in regimes: print(" ", reg, {m: clean[reg][m]["mean_len"] for m in m_names}, "t_sa=", clean[reg]["t_tabu_vs_sa"], "t_ms=", clean[reg]["t_tabu_vs_ms2opt"])

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.parse_args(); run_all()
