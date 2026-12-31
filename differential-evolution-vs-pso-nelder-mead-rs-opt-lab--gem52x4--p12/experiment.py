#!/usr/bin/env python3
"""Exploratory R&D (P12): Differential Evolution (DE/rand/1/bin) vs PSO, Nelder-Mead & Random Search.
Equal evaluation budget (EVAL_BUDGET=3000), 12 seeds, 3 regimes, paired t-tests (df=11).
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
EVAL_BUDGET = 3000

def rastrigin(x):
    return float(10.0 * len(x) + np.sum(x * x - 10.0 * np.cos(2.0 * math.pi * x)))

def rosenbrock(x):
    return float(np.sum(100.0 * (x[1:] - x[:-1]**2)**2 + (1.0 - x[:-1])**2))

def ellipsoid(x):
    w = np.array([10.0**(2.0 * i / max(1, len(x) - 1)) for i in range(len(x))])
    return float(np.sum(w * (x * x)))

def run_de(fn, dim, lo, hi, budget, rng):
    NP = 30
    F, CR = 0.7, 0.9
    pop = rng.uniform(lo, hi, size=(NP, dim))
    fit = np.array([fn(ind) for ind in pop])
    evals = NP
    while evals < budget:
        for i in range(NP):
            if evals >= budget: break
            idxs = [j for j in range(NP) if j != i]
            a, b, c = pop[rng.choice(idxs, 3, replace=False)]
            mutant = np.clip(a + F * (b - c), lo, hi)
            cross = rng.random(dim) < CR
            cross[rng.integers(dim)] = True
            trial = np.where(cross, mutant, pop[i])
            tf = fn(trial)
            evals += 1
            if tf <= fit[i]:
                pop[i] = trial
                fit[i] = tf
    return float(np.min(fit))

def run_pso(fn, dim, lo, hi, budget, rng):
    NP = 30
    w, c1, c2 = 0.729, 1.494, 1.494
    pos = rng.uniform(lo, hi, size=(NP, dim))
    vel = rng.uniform(-(hi - lo)*0.1, (hi - lo)*0.1, size=(NP, dim))
    pbest = pos.copy()
    pfit = np.array([fn(p) for p in pos])
    evals = NP
    gidx = int(np.argmin(pfit))
    gbest = pbest[gidx].copy()
    gfit = float(pfit[gidx])
    while evals < budget:
        for i in range(NP):
            if evals >= budget: break
            r1, r2 = rng.random(dim), rng.random(dim)
            vel[i] = w * vel[i] + c1 * r1 * (pbest[i] - pos[i]) + c2 * r2 * (gbest - pos[i])
            pos[i] = np.clip(pos[i] + vel[i], lo, hi)
            fval = fn(pos[i])
            evals += 1
            if fval < pfit[i]:
                pfit[i] = fval
                pbest[i] = pos[i].copy()
                if fval < gfit:
                    gfit = float(fval)
                    gbest = pos[i].copy()
    return gfit

def run_nelder_mead(fn, dim, lo, hi, budget, rng):
    # Multi-restart Nelder-Mead within equal budget
    best_all = float("inf")
    evals = 0
    while evals + dim + 2 < budget:
        x0 = rng.uniform(lo, hi, size=dim)
        simplex = [x0]
        step = (hi - lo) * 0.15
        for d in range(dim):
            pt = x0.copy()
            pt[d] = np.clip(pt[d] + step, lo, hi)
            simplex.append(pt)
        fvals = [fn(p) for p in simplex]
        evals += dim + 1
        stagnant = 0
        while evals + 4 < budget and stagnant < 40:
            order = np.argsort(fvals)
            simplex = [simplex[i] for i in order]
            fvals = [fvals[i] for i in order]
            if fvals[0] < best_all: best_all = fvals[0]
            if fvals[-1] - fvals[0] < 1e-10:
                break
            centroid = np.mean(simplex[:-1], axis=0)
            xr = np.clip(centroid + (centroid - simplex[-1]), lo, hi)
            fr = fn(xr); evals += 1
            if fvals[0] <= fr < fvals[-2]:
                simplex[-1], fvals[-1] = xr, fr; stagnant = 0
            elif fr < fvals[0]:
                xe = np.clip(centroid + 2.0 * (xr - centroid), lo, hi)
                fe = fn(xe); evals += 1
                if fe < fr: simplex[-1], fvals[-1] = xe, fe
                else: simplex[-1], fvals[-1] = xr, fr
                stagnant = 0
            else:
                xc = np.clip(centroid + 0.5 * (simplex[-1] - centroid), lo, hi)
                fc = fn(xc); evals += 1
                if fc < fvals[-1]:
                    simplex[-1], fvals[-1] = xc, fc; stagnant = 0
                else:
                    for i in range(1, dim + 1):
                        if evals >= budget: break
                        simplex[i] = simplex[0] + 0.5 * (simplex[i] - simplex[0])
                        fvals[i] = fn(simplex[i]); evals += 1
                    stagnant += 1
        best_all = min(best_all, min(fvals))
    return float(best_all)

def run_random(fn, dim, lo, hi, budget, rng):
    pts = rng.uniform(lo, hi, size=(budget, dim))
    return float(min(fn(p) for p in pts))

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = float(np.std(d, ddof=1))
    return 0.0 if sd < 1e-15 else float(np.mean(d)) / (sd / math.sqrt(len(d)))

def main():
    regimes = [
        ("R1_Rastrigin_8D", rastrigin, 8, -5.12, 5.12),
        ("R2_Rosenbrock_6D", rosenbrock, 6, -3.0, 3.0),
        ("R3_Ellipsoid_6D", ellipsoid, 6, -5.0, 5.0),
    ]
    methods = [("DE", run_de), ("PSO", run_pso), ("NelderMead", run_nelder_mead), ("Random", run_random)]
    summary = {}
    for rname, fn, dim, lo, hi in regimes:
        per_m = {m: [] for m, _ in methods}
        for s in SEEDS:
            for m_idx, (m, runner) in enumerate(methods):
                rng = np.random.default_rng(s * 1009 + m_idx * 97)
                per_m[m].append(runner(fn, dim, lo, hi, EVAL_BUDGET, rng))
        summary[rname] = {
            "means": {m: float(np.mean(per_m[m])) for m, _ in methods},
            "stds": {m: float(np.std(per_m[m], ddof=1)) for m, _ in methods},
            "t_de_vs_pso": paired_t(per_m["DE"], per_m["PSO"]),
            "t_de_vs_nm": paired_t(per_m["DE"], per_m["NelderMead"]),
            "t_de_vs_rand": paired_t(per_m["DE"], per_m["Random"]),
        }
        print(f"=== {rname} ===")
        for m, _ in methods:
            print(f"  {m:11s}: {summary[rname]['means'][m]:.4f} +- {summary[rname]['stds'][m]:.4f}")
        print(f"  t(DE-PSO)={summary[rname]['t_de_vs_pso']:.3f}  t(DE-NM)={summary[rname]['t_de_vs_nm']:.3f}  t(DE-Rand)={summary[rname]['t_de_vs_rand']:.3f}")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=140)
    mnames = [m for m, _ in methods]
    colors = ["#2ea043", "#58a6ff", "#d29922", "#8b949e"]
    for ax, (rname, _, _, _, _) in zip(axes, regimes):
        raw_vals = [summary[rname]["means"][m] for m in mnames]
        vals = [max(v, 1e-6) for v in raw_vals]
        bars = ax.bar(mnames, vals, color=colors, edgecolor="#111")
        ax.set_yscale("log")
        ax.set_ylim(min(vals) * 0.4, max(vals) * 3.0)
        ax.set_title(f"{rname}\nFinal Objective (log scale, lower better)", fontsize=9.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for b, rv, v in zip(bars, raw_vals, vals):
            lbl = "<1e-6" if rv < 1e-6 else (f"{rv:.2e}" if rv < 0.01 else f"{rv:.2f}")
            ax.text(b.get_x() + b.get_width()/2, v * 1.25, lbl, ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"P12: Differential Evolution vs PSO, Nelder-Mead & Random (12 Seeds, Budget={EVAL_BUDGET})", fontsize=11.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close()

if __name__ == "__main__":
    main()
