"""Boolean SAT Solver Benchmark (V2): Tarjan 2-SAT vs DPLL vs VSIDS-CDCL (1-UIP) vs WalkSAT."""
import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def verify_model(clauses: list[list[int]], model: dict[int, bool]) -> bool:
    for cl in clauses:
        if not any((model.get(abs(lit), False) if lit > 0 else not model.get(abs(lit), False)) for lit in cl):
            return False
    return True


def solve_2sat_tarjan(n_vars: int, clauses: list[list[int]]) -> tuple[str, dict[int, bool] | None]:
    def lit_node(lit: int) -> int:
        v = abs(lit) - 1
        return 2 * v if lit > 0 else 2 * v + 1

    adj: list[list[int]] = [[] for _ in range(2 * n_vars)]
    for cl in clauses:
        if len(cl) == 0:
            return "UNSAT", None
        if len(cl) == 1:
            a = cl[0]
            adj[lit_node(-a)].append(lit_node(a))
        elif len(cl) == 2:
            a, b = cl
            adj[lit_node(-a)].append(lit_node(b))
            adj[lit_node(-b)].append(lit_node(a))
        else:
            raise ValueError("2-SAT solver requires clauses of length <= 2")

    idx_counter = 0
    indices = [-1] * (2 * n_vars)
    lowlink = [0] * (2 * n_vars)
    on_stack = [False] * (2 * n_vars)
    stack: list[int] = []
    comp = [-1] * (2 * n_vars)
    comp_cnt = 0

    for start in range(2 * n_vars):
        if indices[start] != -1:
            continue
        call_stack = [(start, 0)]
        indices[start] = lowlink[start] = idx_counter
        idx_counter += 1
        stack.append(start)
        on_stack[start] = True
        while call_stack:
            v, ei = call_stack[-1]
            if ei < len(adj[v]):
                call_stack[-1] = (v, ei + 1)
                w = adj[v][ei]
                if indices[w] == -1:
                    indices[w] = lowlink[w] = idx_counter
                    idx_counter += 1
                    stack.append(w)
                    on_stack[w] = True
                    call_stack.append((w, 0))
                elif on_stack[w]:
                    if indices[w] < lowlink[v]:
                        lowlink[v] = indices[w]
            else:
                call_stack.pop()
                if call_stack:
                    parent = call_stack[-1][0]
                    if lowlink[v] < lowlink[parent]:
                        lowlink[parent] = lowlink[v]
                if lowlink[v] == indices[v]:
                    while True:
                        w = stack.pop()
                        on_stack[w] = False
                        comp[w] = comp_cnt
                        if w == v:
                            break
                    comp_cnt += 1

    model = {}
    for v in range(1, n_vars + 1):
        cp = comp[2 * (v - 1)]
        cn = comp[2 * (v - 1) + 1]
        if cp == cn:
            return "UNSAT", None
        model[v] = cp < cn
    return "SAT", model


def solve_dpll(n_vars: int, clauses: list[list[int]], max_decisions: int = 50000) -> tuple[str, dict[int, bool] | None, int]:
    """V2 Fix (R1/R2 P0): Returns explicit SAT / UNSAT / UNKNOWN status."""
    decisions = 0
    timed_out = False

    def simplify(cls: list[list[int]], assign: dict[int, bool]) -> tuple[list[list[int]] | None, dict[int, bool]]:
        assign = dict(assign)
        cur = [list(c) for c in cls]
        while True:
            unit = None
            new_cur = []
            for cl in cur:
                sat = False
                rem = []
                for lit in cl:
                    v = abs(lit)
                    if v in assign:
                        if (lit > 0 and assign[v]) or (lit < 0 and not assign[v]):
                            sat = True
                            break
                    else:
                        rem.append(lit)
                if sat:
                    continue
                if not rem:
                    return None, assign
                if len(rem) == 1 and unit is None:
                    unit = rem[0]
                new_cur.append(rem)
            cur = new_cur
            if unit is None:
                return cur, assign
            assign[abs(unit)] = unit > 0

    def rec(cls: list[list[int]], assign: dict[int, bool]):
        nonlocal decisions, timed_out
        if timed_out:
            return None
        if decisions >= max_decisions:
            timed_out = True
            return None
        simp, assign = simplify(cls, assign)
        if simp is None:
            return None
        if not simp:
            for v in range(1, n_vars + 1):
                assign.setdefault(v, False)
            return assign
        # Pick first unassigned variable in smallest clause (chronological DPLL)
        min_cl = min(simp, key=len)
        lit = min_cl[0]
        decisions += 1
        a1 = dict(assign)
        a1[abs(lit)] = lit > 0
        res = rec(simp, a1)
        if res is not None:
            return res
        if timed_out:
            return None
        a2 = dict(assign)
        a2[abs(lit)] = lit < 0
        return rec(simp, a2)

    ans = rec(clauses, {})
    if ans is not None:
        return "SAT", ans, decisions
    return ("UNKNOWN" if timed_out else "UNSAT"), None, decisions


def solve_walksat(n_vars: int, clauses: list[list[int]], max_flips: int = 3000, p_noise: float = 0.4, seed: int = 0) -> tuple[str, dict[int, bool] | None, int]:
    rng = random.Random(seed)
    assign = {v: bool(rng.getrandbits(1)) for v in range(1, n_vars + 1)}
    var_to_clauses: dict[int, list[int]] = {v: [] for v in range(1, n_vars + 1)}
    for ci, cl in enumerate(clauses):
        for lit in cl:
            var_to_clauses[abs(lit)].append(ci)

    def clause_sat_count(cl: list[int]) -> int:
        return sum(1 for lit in cl if (assign[abs(lit)] if lit > 0 else not assign[abs(lit)]))

    sat_counts = [clause_sat_count(cl) for cl in clauses]
    unsat_set = {ci for ci, sc in enumerate(sat_counts) if sc == 0}

    for flips in range(1, max_flips + 1):
        if not unsat_set:
            return "SAT", assign, flips - 1
        ci = rng.choice(tuple(unsat_set))
        cl = clauses[ci]
        if rng.random() < p_noise:
            var = abs(rng.choice(cl))
        else:
            # True O(deg(v)) break-count minimization using occurrence lists
            best_v, best_brk = abs(cl[0]), 10 ** 9
            for lit in cl:
                v = abs(lit)
                brk = 0
                for c_idx in var_to_clauses[v]:
                    if sat_counts[c_idx] == 1:
                        # Check if v is the sole satisfying literal
                        for l2 in clauses[c_idx]:
                            if abs(l2) == v and ((l2 > 0) == assign[v]):
                                brk += 1
                                break
                if brk < best_brk:
                    best_brk = brk
                    best_v = v
            var = best_v

        old_val = assign[var]
        assign[var] = not old_val
        for c_idx in var_to_clauses[var]:
            delta = 0
            for lit in clauses[c_idx]:
                if abs(lit) == var:
                    delta += 1 if ((lit > 0) == assign[var]) else -1
            sat_counts[c_idx] += delta
            if sat_counts[c_idx] == 0:
                unsat_set.add(c_idx)
            else:
                unsat_set.discard(c_idx)
    return "UNKNOWN", None, max_flips


def solve_cdcl(n_vars: int, clauses: list[list[int]], max_conflicts: int = 20000) -> tuple[str, dict[int, bool] | None, int, int]:
    """V2 Fix (R1/R2 P0): 1-UIP CDCL with VSIDS activity decay, explicit SAT/UNSAT/UNKNOWN, & decision/conflict counts."""
    db = [list(dict.fromkeys(cl)) for cl in clauses]
    if any(len(cl) == 0 for cl in db):
        return "UNSAT", None, 0, 0

    assign: dict[int, bool] = {}
    level: dict[int, int] = {}
    reason: dict[int, list[int] | None] = {}
    trail: list[int] = []
    activity = {v: 1.0 for v in range(1, n_vars + 1)}
    bump_inc = 1.0
    dl = 0
    conflicts = 0
    decisions = 0

    def lit_val(lit: int) -> int:
        v = abs(lit)
        if v not in assign:
            return 0
        return 1 if ((lit > 0 and assign[v]) or (lit < 0 and not assign[v])) else -1

    def propagate() -> list[int] | None:
        changed = True
        while changed:
            changed = False
            for cl in db:
                undef = None
                undef_cnt = 0
                sat = False
                for lit in cl:
                    lv = lit_val(lit)
                    if lv == 1:
                        sat = True
                        break
                    if lv == 0:
                        undef_cnt += 1
                        undef = lit
                if sat:
                    continue
                if undef_cnt == 0:
                    return cl
                if undef_cnt == 1 and undef is not None:
                    v = abs(undef)
                    assign[v] = undef > 0
                    level[v] = dl
                    reason[v] = cl
                    trail.append(v)
                    changed = True
        return None

    while True:
        confl = propagate()
        if confl is not None:
            conflicts += 1
            if dl == 0:
                return "UNSAT", None, decisions, conflicts
            if conflicts >= max_conflicts:
                return "UNKNOWN", None, decisions, conflicts

            learnt = list(confl)
            t_idx = len(trail) - 1
            while sum(1 for l in learnt if level.get(abs(l), 0) == dl) > 1 and t_idx >= 0:
                v = trail[t_idx]
                t_idx -= 1
                if any(abs(l) == v for l in learnt) and reason.get(v) is not None:
                    res_cl = reason[v]
                    learnt = list({l for l in learnt + res_cl if abs(l) != v})

            if not learnt:
                return "UNSAT", None, decisions, conflicts

            # VSIDS bump on variables in learnt clause
            for l in learnt:
                activity[abs(l)] += bump_inc
            bump_inc *= 1.05
            if bump_inc > 1e10:
                for v in activity:
                    activity[v] *= 1e-10
                bump_inc *= 1e-10

            db.append(learnt)
            other_lvls = [level.get(abs(l), 0) for l in learnt if level.get(abs(l), 0) < dl]
            bt_dl = max(other_lvls) if other_lvls else 0
            while trail and level[trail[-1]] > bt_dl:
                v = trail.pop()
                del assign[v]
                del level[v]
                del reason[v]
            dl = bt_dl
        else:
            if len(assign) == n_vars:
                return "SAT", dict(assign), decisions, conflicts
            # VSIDS decision heuristic
            unassigned = [v for v in range(1, n_vars + 1) if v not in assign]
            pick = max(unassigned, key=lambda v: activity[v])
            dl += 1
            decisions += 1
            assign[pick] = False
            level[pick] = dl
            reason[pick] = None
            trail.append(pick)


def gen_random_ksat(n_vars: int, m_clauses: int, k: int, seed: int) -> list[list[int]]:
    rng = random.Random(seed)
    clauses = []
    for _ in range(m_clauses):
        vs = rng.sample(range(1, n_vars + 1), k)
        clauses.append([v if rng.random() < 0.5 else -v for v in vs])
    return clauses


def gen_structured_deadend_unsat(n_prefix: int = 12) -> tuple[int, list[list[int]]]:
    """Structured UNSAT with unrelated prefix variables + tiny 3-var UNSAT core at the end.
    Chronological DPLL thrashes across 2^n_prefix branches; 1-UIP CDCL learns the core and jumps to dl=0!"""
    clauses = []
    # Irrelevant prefix clauses over vars 1..n_prefix (satisfiable in 2^n_prefix ways)
    for i in range(1, n_prefix + 1):
        clauses.append([i, i + 1] if i < n_prefix else [i, -1])
    # 3-variable UNSAT core on variables n_prefix+1 .. n_prefix+3
    a, b, c = n_prefix + 1, n_prefix + 2, n_prefix + 3
    for sa in (a, -a):
        for sb in (b, -b):
            for sc in (c, -c):
                clauses.append([sa, sb, sc])
    return n_prefix + 3, clauses


def run_benchmark():
    results = {}
    n_seeds = 12

    # Regime 1: Random 2-SAT (60 vars, 75 clauses, 12 seeds)
    t_tarjan, t_dpll, t_cdcl, t_walk_sat = [], [], [], []
    d_dpll, d_cdcl = [], []
    sat_cnt = 0
    for s in range(n_seeds):
        cls = gen_random_ksat(60, 75, 2, 100 + s)
        t0 = time.perf_counter_ns()
        st1, m1 = solve_2sat_tarjan(60, cls)
        t_tarjan.append((time.perf_counter_ns() - t0) / 1e6)

        t0 = time.perf_counter_ns()
        st2, m2, dec2 = solve_dpll(60, cls)
        t_dpll.append((time.perf_counter_ns() - t0) / 1e6)
        d_dpll.append(dec2)

        t0 = time.perf_counter_ns()
        st3, m3, dec3, _ = solve_cdcl(60, cls)
        t_cdcl.append((time.perf_counter_ns() - t0) / 1e6)
        d_cdcl.append(dec3)

        assert st1 == st2 == st3
        if st1 == "SAT":
            sat_cnt += 1
            assert verify_model(cls, m1) and verify_model(cls, m2) and verify_model(cls, m3)
            t0 = time.perf_counter_ns()
            st4, m4, _ = solve_walksat(60, cls, max_flips=3000, seed=s)
            t_walk_sat.append((time.perf_counter_ns() - t0) / 1e6)
            if st4 == "SAT":
                assert verify_model(cls, m4)

    results["random_2sat_60v"] = {
        "n_vars": 60,
        "n_clauses": 75,
        "n_seeds": n_seeds,
        "sat_rate": round(sat_cnt / n_seeds, 3),
        "Tarjan-2SAT_median_ms": round(float(np.median(t_tarjan)), 4),
        "Tarjan-2SAT_iqr_ms": round(float(np.percentile(t_tarjan, 75) - np.percentile(t_tarjan, 25)), 4),
        "DPLL_median_ms": round(float(np.median(t_dpll)), 4),
        "DPLL_iqr_ms": round(float(np.percentile(t_dpll, 75) - np.percentile(t_dpll, 25)), 4),
        "DPLL_median_decisions": int(np.median(d_dpll)),
        "CDCL_median_ms": round(float(np.median(t_cdcl)), 4),
        "CDCL_iqr_ms": round(float(np.percentile(t_cdcl, 75) - np.percentile(t_cdcl, 25)), 4),
        "CDCL_median_decisions": int(np.median(d_cdcl)),
        "WalkSAT_sat_only_median_ms": round(float(np.median(t_walk_sat)), 4) if t_walk_sat else 0.0,
        "WalkSAT_sat_only_iqr_ms": round(float(np.percentile(t_walk_sat, 75) - np.percentile(t_walk_sat, 25)), 4) if t_walk_sat else 0.0,
    }

    # Regime 2: Phase-Transition 3-SAT (28 vars, 118 clauses, 12 seeds)
    t_dpll3, t_cdcl3, t_walk3_sat = [], [], []
    d_dpll3, d_cdcl3 = [], []
    sat3, walk_hits = 0, 0
    for s in range(n_seeds):
        cls = gen_random_ksat(28, 118, 3, 200 + s)
        t0 = time.perf_counter_ns()
        st_d, md, dec_d = solve_dpll(28, cls)
        t_dpll3.append((time.perf_counter_ns() - t0) / 1e6)
        d_dpll3.append(dec_d)

        t0 = time.perf_counter_ns()
        st_c, mc, dec_c, _ = solve_cdcl(28, cls)
        t_cdcl3.append((time.perf_counter_ns() - t0) / 1e6)
        d_cdcl3.append(dec_c)

        assert st_d == st_c
        if st_d == "SAT":
            sat3 += 1
            assert verify_model(cls, md) and verify_model(cls, mc)
            t0 = time.perf_counter_ns()
            st_w, mw, _ = solve_walksat(28, cls, max_flips=4000, seed=s)
            t_walk3_sat.append((time.perf_counter_ns() - t0) / 1e6)
            if st_w == "SAT":
                walk_hits += 1
                assert verify_model(cls, mw)

    results["phase_transition_3sat"] = {
        "n_vars": 28,
        "n_clauses": 118,
        "n_seeds": n_seeds,
        "sat_rate": round(sat3 / n_seeds, 3),
        "walksat_sat_recall": round(walk_hits / max(sat3, 1), 3),
        "DPLL_median_ms": round(float(np.median(t_dpll3)), 4),
        "DPLL_iqr_ms": round(float(np.percentile(t_dpll3, 75) - np.percentile(t_dpll3, 25)), 4),
        "DPLL_median_decisions": int(np.median(d_dpll3)),
        "CDCL_median_ms": round(float(np.median(t_cdcl3)), 4),
        "CDCL_iqr_ms": round(float(np.percentile(t_cdcl3, 75) - np.percentile(t_cdcl3, 25)), 4),
        "CDCL_median_decisions": int(np.median(d_cdcl3)),
        "WalkSAT_sat_only_median_ms": round(float(np.median(t_walk3_sat)), 4) if t_walk3_sat else 0.0,
        "WalkSAT_sat_only_iqr_ms": round(float(np.percentile(t_walk3_sat, 75) - np.percentile(t_walk3_sat, 25)), 4) if t_walk3_sat else 0.0,
    }

    # Regime 3: Structured Dead-End UNSAT (CDCL backjumping vs chronological DPLL thrashing)
    nv_s, cls_s = gen_structured_deadend_unsat(11)
    t_d_runs, t_c_runs = [], []
    for _ in range(5):
        t0 = time.perf_counter_ns()
        st_d, _, dec_d = solve_dpll(nv_s, cls_s)
        t_d_runs.append((time.perf_counter_ns() - t0) / 1e6)
        t0 = time.perf_counter_ns()
        st_c, _, dec_c, conf_c = solve_cdcl(nv_s, cls_s)
        t_c_runs.append((time.perf_counter_ns() - t0) / 1e6)
        assert st_d == "UNSAT" and st_c == "UNSAT"

    results["structured_deadend_unsat"] = {
        "n_vars": nv_s,
        "n_clauses": len(cls_s),
        "DPLL_median_ms": round(float(np.median(t_d_runs)), 4),
        "DPLL_decisions": dec_d,
        "CDCL_median_ms": round(float(np.median(t_c_runs)), 4),
        "CDCL_decisions": dec_c,
        "CDCL_conflicts": conf_c,
    }
    return results


def plot_results(results: dict, out_png: Path):
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.0), dpi=150)

    # Panel 1: 2-SAT
    r1 = results["random_2sat_60v"]
    m1 = ["Tarjan-2SAT", "DPLL", "CDCL", "WalkSAT\n(SAT-only)"]
    v1 = [r1["Tarjan-2SAT_median_ms"], r1["DPLL_median_ms"], r1["CDCL_median_ms"], r1["WalkSAT_sat_only_median_ms"]]
    e1 = [r1["Tarjan-2SAT_iqr_ms"], r1["DPLL_iqr_ms"], r1["CDCL_iqr_ms"], r1["WalkSAT_sat_only_iqr_ms"]]
    axes[0].bar(m1, v1, color=["#009E73", "#0072B2", "#CC79A7", "#E69F00"], yerr=e1, capsize=4)
    axes[0].set_yscale("log")
    axes[0].set_title("Random 2-SAT (60 vars, 75 clauses, 12 seeds)")
    axes[0].set_ylabel("Median Runtime (ms, log, bars=IQR)")
    axes[0].grid(True, axis="y", alpha=0.3)

    # Panel 2: Phase-Transition 3-SAT
    r2 = results["phase_transition_3sat"]
    m2 = ["DPLL", "CDCL", "WalkSAT\n(SAT-only)"]
    v2 = [r2["DPLL_median_ms"], r2["CDCL_median_ms"], r2["WalkSAT_sat_only_median_ms"]]
    e2 = [r2["DPLL_iqr_ms"], r2["CDCL_iqr_ms"], r2["WalkSAT_sat_only_iqr_ms"]]
    axes[1].bar(m2, v2, color=["#0072B2", "#CC79A7", "#E69F00"], yerr=e2, capsize=4)
    axes[1].set_yscale("log")
    axes[1].set_title("Phase-Transition 3-SAT (28 vars, 118 clauses, 12 seeds)")
    axes[1].set_ylabel("Median Runtime (ms, log, bars=IQR)")
    axes[1].grid(True, axis="y", alpha=0.3)

    # Panel 3: Structured Dead-End UNSAT (CDCL wins dramatically!)
    r3 = results["structured_deadend_unsat"]
    m3 = ["DPLL\n(Chronological)", "CDCL\n(1-UIP + VSIDS)"]
    v3 = [r3["DPLL_median_ms"], r3["CDCL_median_ms"]]
    bars = axes[2].bar(m3, v3, color=["#0072B2", "#CC79A7"])
    axes[2].set_ylim(0, max(v3) * 1.24)
    axes[2].set_title("Structured Dead-End UNSAT (14 vars)")
    axes[2].set_ylabel("Median Runtime to Prove UNSAT (ms)")
    axes[2].grid(True, axis="y", alpha=0.3)
    labels_p3 = [f"{v3[0]:.2f} ms\n({r3['DPLL_decisions']} dec)", f"{v3[1]:.2f} ms\n({r3['CDCL_decisions']} dec)"]
    for bar, txt in zip(bars, labels_p3):
        axes[2].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(v3) * 0.03, txt, ha="center", va="bottom", fontsize=9)

    fig.suptitle("Boolean SAT Solver Benchmark: Tarjan 2-SAT vs DPLL vs VSIDS-CDCL (1-UIP) vs WalkSAT", fontsize=12.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump(results, f, indent=2)
    plot_results(results, root / "assets" / "benchmark.png")
    print("P04 V2 done")


if __name__ == "__main__":
    main()
