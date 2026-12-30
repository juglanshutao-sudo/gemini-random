#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 21 P13):
Random 3-SAT Phase Transition (alpha = 2.5, 4.26, 5.5) —
Naive Backtracking vs DPLL (Unit Propagation) vs WalkSAT Local Search.
"""
import argparse
import json
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Falsified",
}


def gen_random_3sat(n_vars: int, n_clauses: int, seed: int):
    rng = random.Random(seed)
    clauses = []
    for _ in range(n_clauses):
        vs = rng.sample(range(1, n_vars + 1), 3)
        clause = tuple(v if rng.random() < 0.5 else -v for v in vs)
        clauses.append(clause)
    return clauses


def verify_assignment(clauses, assign):
    for cl in clauses:
        if not any((lit > 0 and assign.get(lit, False)) or (lit < 0 and not assign.get(-lit, True)) for lit in cl):
            return False
    return True


def solve_naive_bt(clauses, n_vars: int, node_limit=60000):
    """Simple backtracking with immediate clause falsification pruning (NO unit propagation)."""
    assign = [0] * (n_vars + 1)  # 0=unassigned, 1=True, -1=False
    # Pre-index clauses by highest variable index for fast check
    by_max_var = [[] for _ in range(n_vars + 1)]
    for cl in clauses:
        mv = max(abs(l) for l in cl)
        by_max_var[mv].append(cl)

    nodes = 0
    hit_limit = False

    def bt(v):
        nonlocal nodes, hit_limit
        nodes += 1
        if nodes > node_limit:
            hit_limit = True
            return None
        if v > n_vars:
            return {i: (assign[i] == 1) for i in range(1, n_vars + 1)}
        for val in (1, -1):
            assign[v] = val
            ok = True
            for cl in by_max_var[v]:
                if not any((l > 0 and assign[l] == 1) or (l < 0 and assign[-l] == -1) for l in cl):
                    ok = False
                    break
            if ok:
                res = bt(v + 1)
                if res is not None or hit_limit:
                    return res
        assign[v] = 0
        return None

    sol = bt(1)
    status = "LIMIT" if hit_limit else ("SAT" if sol is not None else "UNSAT")
    return status, sol, nodes


def solve_dpll(clauses, n_vars: int):
    """Exact DPLL solver with iterative Unit Propagation."""
    nodes = 0

    def simplify(cnf, lit):
        new_cnf = []
        neg = -lit
        for cl in cnf:
            if lit in cl:
                continue
            if neg in cl:
                nc = tuple(x for x in cl if x != neg)
                if not nc:
                    return None
                new_cnf.append(nc)
            else:
                new_cnf.append(cl)
        return new_cnf

    def dpll(cnf, assign):
        nonlocal nodes
        nodes += 1
        # Unit propagation
        while True:
            unit = None
            for cl in cnf:
                if len(cl) == 1:
                    unit = cl[0]
                    break
            if unit is None:
                break
            assign = dict(assign)
            assign[abs(unit)] = (unit > 0)
            cnf = simplify(cnf, unit)
            if cnf is None:
                return None
            if not cnf:
                return assign

        if not cnf:
            return assign

        # Choose literal from shortest clause (MOMs-like heuristic)
        shortest = min(cnf, key=len)
        lit = shortest[0]
        for branch in (lit, -lit):
            nc = simplify(cnf, branch)
            if nc is not None:
                na = dict(assign)
                na[abs(branch)] = (branch > 0)
                res = dpll(nc, na)
                if res is not None:
                    return res
        return None

    sol = dpll(list(clauses), {})
    if sol is not None:
        for i in range(1, n_vars + 1):
            sol.setdefault(i, False)
        return "SAT", sol, nodes
    return "UNSAT", None, nodes


def solve_walksat(clauses, n_vars: int, seed: int, max_flips=12000, p_noise=0.4):
    """WalkSAT stochastic local search (incomplete: returns SAT or UNKNOWN)."""
    rng = random.Random(seed)
    assign = {i: rng.choice([True, False]) for i in range(1, n_vars + 1)}
    var_clauses = {i: [] for i in range(1, n_vars + 1)}
    for idx, cl in enumerate(clauses):
        for lit in cl:
            var_clauses[abs(lit)].append(idx)

    sat_count = []
    unsat = set()
    for idx, cl in enumerate(clauses):
        cnt = sum(1 for l in cl if (l > 0 and assign[l]) or (l < 0 and not assign[-l]))
        sat_count.append(cnt)
        if cnt == 0:
            unsat.add(idx)

    for flip in range(1, max_flips + 1):
        if not unsat:
            return "SAT", assign, flip
        c_idx = rng.choice(tuple(unsat))
        cl = clauses[c_idx]
        cand_vars = [abs(l) for l in cl]
        if rng.random() < p_noise:
            chosen = rng.choice(cand_vars)
        else:
            # Pick variable minimizing break count
            best_v = cand_vars[0]
            best_break = 10**9
            for v in cand_vars:
                brk = 0
                for ci in var_clauses[v]:
                    if sat_count[ci] == 1:
                        # Check if v is the sole satisfying literal
                        for l in clauses[ci]:
                            if abs(l) == v and ((l > 0 and assign[v]) or (l < 0 and not assign[v])):
                                brk += 1
                                break
                if brk < best_break:
                    best_break = brk
                    best_v = v
            chosen = best_v

        # Flip chosen and update sat_count incrementally
        old_val = assign[chosen]
        assign[chosen] = not old_val
        for ci in var_clauses[chosen]:
            delta = 0
            for l in clauses[ci]:
                if abs(l) == chosen:
                    was_true = (l > 0 and old_val) or (l < 0 and not old_val)
                    delta += (-1 if was_true else 1)
            sat_count[ci] += delta
            if sat_count[ci] == 0:
                unsat.add(ci)
            else:
                unsat.discard(ci)

    return "UNKNOWN", None, max_flips


def _iqr(xs):
    q = statistics.quantiles(xs, n=4)
    return round(q[2] - q[0], 3)


def self_test():
    for seed in range(1, 11):
        cl = gen_random_3sat(14, 58, seed)
        s1, a1, _ = solve_naive_bt(cl, 14)
        s2, a2, _ = solve_dpll(cl, 14)
        assert s1 == s2, f"Mismatch seed={seed}: bt={s1}, dpll={s2}"
        if s2 == "SAT":
            assert verify_assignment(cl, a2)
            s3, a3, _ = solve_walksat(cl, 14, seed + 99, max_flips=5000)
            if s3 == "SAT":
                assert verify_assignment(cl, a3)
    print(json.dumps({"self_test": "PASS", "cases_verified": 10}))


def run_benchmark(out_dir: Path):
    seeds = list(range(701, 713))  # 12 seeds
    n_vars = 32
    regimes = [
        ("under_alpha_2.5", 2.5, int(round(32 * 2.5))),
        ("critical_alpha_4.26", 4.26, int(round(32 * 4.26))),
        ("over_alpha_5.5", 5.5, int(round(32 * 5.5))),
    ]
    summary = {}
    raw_ms = {}

    for name, alpha, m_clauses in regimes:
        bt_ms, dpll_ms, ws_ms = [], [], []
        sat_cnt = 0
        ws_sat_cnt = 0
        bt_limit_hits = 0

        for s in seeds:
            clauses = gen_random_3sat(n_vars, m_clauses, s + m_clauses * 10)
            order = ["bt", "dpll", "ws"]
            random.Random(s).shuffle(order)
            st_dpll = None
            for alg in order:
                t0 = time.perf_counter()
                if alg == "bt":
                    st, sol, _ = solve_naive_bt(clauses, n_vars, node_limit=45000)
                    bt_ms.append((time.perf_counter() - t0) * 1000.0)
                    if st == "LIMIT":
                        bt_limit_hits += 1
                    elif st == "SAT":
                        assert verify_assignment(clauses, sol)
                elif alg == "dpll":
                    st, sol, _ = solve_dpll(clauses, n_vars)
                    dpll_ms.append((time.perf_counter() - t0) * 1000.0)
                    st_dpll = st
                    if st == "SAT":
                        assert verify_assignment(clauses, sol)
                        sat_cnt += 1
                else:
                    st, sol, _ = solve_walksat(clauses, n_vars, s + 500, max_flips=8000)
                    ws_ms.append((time.perf_counter() - t0) * 1000.0)
                    if st == "SAT":
                        assert verify_assignment(clauses, sol)
                        ws_sat_cnt += 1

        summary[name] = {
            "alpha": alpha,
            "m_clauses": m_clauses,
            "exact_sat_count": f"{sat_cnt}/12",
            "walksat_sat_found": ws_sat_cnt,
            "walksat_unsat_proofs": 0,
            "bt_limit_hits": bt_limit_hits,
            "bt_median_ms": round(statistics.median(bt_ms), 3),
            "bt_iqr_ms": _iqr(bt_ms),
            "dpll_median_ms": round(statistics.median(dpll_ms), 3),
            "dpll_iqr_ms": _iqr(dpll_ms),
            "walksat_median_ms": round(statistics.median(ws_ms), 3),
            "walksat_iqr_ms": _iqr(ws_ms),
            "bt_over_dpll_ratio": round(statistics.median(bt_ms) / max(statistics.median(dpll_ms), 1e-6), 2),
        }
        raw_ms[name] = {
            "bt": [round(v, 3) for v in bt_ms],
            "dpll": [round(v, 3) for v in dpll_ms],
            "walksat": [round(v, 3) for v in ws_ms],
        }

    crit = summary["critical_alpha_4.26"]
    und = summary["under_alpha_2.5"]
    ovr = summary["over_alpha_5.5"]
    h1_pass = crit["bt_over_dpll_ratio"] >= 5.0
    h2_pass = (und["walksat_sat_found"] >= 10) and (ovr["walksat_unsat_proofs"] == 0) and (ovr["dpll_median_ms"] < ovr["walksat_median_ms"])

    if h1_pass and h2_pass:
        verdict = "成立"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Random 3-SAT Phase Transition (n=32): Naive Backtracking vs DPLL (Unit Prop) vs WalkSAT",
        "n_vars": n_vars,
        "seeds": seeds,
        "preregistered_hypotheses": {
            "H1": "At critical phase transition (alpha=4.26, n=32), DPLL beats Naive Backtracking by >=5.0x median speedup.",
            "H2": "On underconstrained (alpha=2.5), WalkSAT solves >=10/12 SAT instances; on overconstrained UNSAT (alpha=5.5), WalkSAT produces 0 UNSAT proofs and wastes its flip budget slower than DPLL.",
        },
        "checks": {"H1_pass": h1_pass, "H2_pass": h2_pass, "crit_bt_over_dpll": crit["bt_over_dpll_ratio"]},
        "verdict": verdict,
        "summary": summary,
        "raw_ms": raw_ms,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    names = [r[0] for r in regimes]
    xlabels = ["Underconstrained\n(alpha=2.5, SAT)", "Critical Phase\n(alpha=4.26, Peak)", "Overconstrained\n(alpha=5.5, UNSAT)"]
    x = [0, 1, 2]
    w = 0.25

    ax = axes[0]
    b1 = ax.bar([i - w for i in x], [summary[k]["bt_median_ms"] for k in names], w, label="Naive Backtracking", color="#ef4444")
    b2 = ax.bar(x, [summary[k]["dpll_median_ms"] for k in names], w, label="DPLL (Unit Prop)", color="#10b981")
    b3 = ax.bar([i + w for i in x], [summary[k]["walksat_median_ms"] for k in names], w, label="WalkSAT (Incomplete)", color="#f59e0b")
    ax.set_yscale("log")
    ax.set_ylabel("Median Runtime (ms, log scale)")
    ax.set_title("Random 3-SAT Runtime across Phase Transition (n=32)")
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7.5, xytext=(0, 3), textcoords="offset points")

    ax2 = axes[1]
    sat_rates = [int(summary[k]["exact_sat_count"].split("/")[0]) / 12.0 * 100 for k in names]
    ws_rates = [summary[k]["walksat_sat_found"] / 12.0 * 100 for k in names]
    s1 = ax2.bar([i - 0.17 for i in x], sat_rates, 0.34, label="Exact SAT % (DPLL)", color="#6366f1")
    s2 = ax2.bar([i + 0.17 for i in x], ws_rates, 0.34, label="WalkSAT Solved %", color="#f59e0b")
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("Instances Solved as SAT (%)")
    ax2.set_title("3-SAT Phase Transition & WalkSAT Completeness Gap")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)
    for bars in (s1, s2):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{h:.0f}%", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=8, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"Random 3-SAT Phase Transition Lab (DPLL vs WalkSAT) — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
