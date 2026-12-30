import json, random, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def verify_model(clauses: list, model: dict) -> bool:
    for cl in clauses:
        if not any((model.get(abs(lit), False) if lit > 0 else not model.get(abs(lit), False)) for lit in cl):
            return False
    return True


def solve_2sat_tarjan(n_vars: int, clauses: list):
    # Aspvall-Plass-Tarjan (1979) linear-time SCC 2-SAT solver
    # Node mapping: +v -> 2*(v-1), -v -> 2*(v-1)+1
    def nid(lit: int) -> int:
        v = abs(lit) - 1
        return 2 * v if lit > 0 else 2 * v + 1

    adj = [[] for _ in range(2 * n_vars)]
    for cl in clauses:
        if len(cl) == 1:
            a = cl[0]
            adj[nid(-a)].append(nid(a))
        elif len(cl) == 2:
            a, b = cl
            adj[nid(-a)].append(nid(b))
            adj[nid(-b)].append(nid(a))
        else:
            raise ValueError("2-SAT solver requires clauses of length <= 2")

    index = 0
    indices = [-1] * (2 * n_vars)
    lowlink = [0] * (2 * n_vars)
    on_stack = [False] * (2 * n_vars)
    stack = []
    comp = [-1] * (2 * n_vars)
    comp_cnt = 0

    for start in range(2 * n_vars):
        if indices[start] != -1:
            continue
        call_stack = [(start, 0)]
        indices[start] = lowlink[start] = index
        index += 1
        stack.append(start)
        on_stack[start] = True
        while call_stack:
            u, ei = call_stack[-1]
            if ei < len(adj[u]):
                call_stack[-1] = (u, ei + 1)
                w = adj[u][ei]
                if indices[w] == -1:
                    indices[w] = lowlink[w] = index
                    index += 1
                    stack.append(w)
                    on_stack[w] = True
                    call_stack.append((w, 0))
                elif on_stack[w]:
                    if indices[w] < lowlink[u]:
                        lowlink[u] = indices[w]
            else:
                call_stack.pop()
                if call_stack:
                    p = call_stack[-1][0]
                    if lowlink[u] < lowlink[p]:
                        lowlink[p] = lowlink[u]
                if lowlink[u] == indices[u]:
                    while True:
                        w = stack.pop()
                        on_stack[w] = False
                        comp[w] = comp_cnt
                        if w == u:
                            break
                    comp_cnt += 1

    model = {}
    for v in range(1, n_vars + 1):
        cp, cn = comp[2 * (v - 1)], comp[2 * (v - 1) + 1]
        if cp == cn:
            return False, None
        # Tarjan emits SCCs in reverse topological order -> smaller comp id is later in implication order
        model[v] = cp < cn
    return True, model


def _unit_propagate(clauses: list, assign: dict):
    changed = True
    while changed:
        changed = False
        for cl in clauses:
            sat = False
            unset = []
            for lit in cl:
                v = abs(lit)
                if v in assign:
                    if (lit > 0 and assign[v]) or (lit < 0 and not assign[v]):
                        sat = True
                        break
                else:
                    unset.append(lit)
            if sat:
                continue
            if not unset:
                return False
            if len(unset) == 1:
                u = unset[0]
                assign[abs(u)] = (u > 0)
                changed = True
    return True


def solve_dpll(n_vars: int, clauses: list, max_decisions: int = 50000):
    decisions = 0

    def dfs(assign: dict):
        nonlocal decisions
        if not _unit_propagate(clauses, assign):
            return None
        if len(assign) == n_vars:
            return assign
        if decisions >= max_decisions:
            return None
        # Pick first unassigned variable appearing in shortest unsatisfied clause
        best_v = None
        best_len = 10**9
        for cl in clauses:
            sat = False
            unset = []
            for lit in cl:
                v = abs(lit)
                if v in assign:
                    if (lit > 0 and assign[v]) or (lit < 0 and not assign[v]):
                        sat = True
                        break
                else:
                    unset.append(v)
            if not sat and unset and len(unset) < best_len:
                best_len = len(unset)
                best_v = unset[0]
        if best_v is None:
            for v in range(1, n_vars + 1):
                if v not in assign:
                    assign[v] = False
            return assign
        decisions += 1
        for val in (True, False):
            nxt = dict(assign)
            nxt[best_v] = val
            res = dfs(nxt)
            if res is not None:
                return res
        return None

    sol = dfs({})
    return (sol is not None), sol, decisions


def solve_walksat(n_vars: int, clauses: list, p_noise: float = 0.4, max_flips: int = 8000, seed: int = 0):
    rng = random.Random(seed)
    assign = {v: rng.choice([True, False]) for v in range(1, n_vars + 1)}
    for flip in range(max_flips):
        unsat = [cl for cl in clauses if not any((assign[abs(l)] if l > 0 else not assign[abs(l)]) for l in cl)]
        if not unsat:
            return True, assign, flip
        cl = rng.choice(unsat)
        if rng.random() < p_noise:
            var = abs(rng.choice(cl))
        else:
            # Pick variable minimizing break count
            best_var, best_breaks = abs(cl[0]), 10**9
            for lit in cl:
                v = abs(lit)
                assign[v] = not assign[v]
                breaks = sum(1 for c in clauses if not any((assign[abs(l)] if l > 0 else not assign[abs(l)]) for l in c))
                assign[v] = not assign[v]
                if breaks < best_breaks:
                    best_breaks, best_var = breaks, v
            var = best_var
        assign[var] = not assign[var]
    return False, None, max_flips


def solve_cdcl(n_vars: int, clauses: list, max_conflicts: int = 10000):
    # CDCL with decision-level trail, conflict clause learning (1-UIP / decision-clause), and non-chronological backjumping
    db = [list(cl) for cl in clauses]
    assign = {}
    level = {}
    reason = {}
    trail = []
    conflicts = 0

    def lit_val(lit: int):
        v = abs(lit)
        if v not in assign:
            return None
        return assign[v] if lit > 0 else not assign[v]

    def propagate(dl: int):
        changed = True
        while changed:
            changed = False
            for cl in db:
                sat = False
                unset = []
                for lit in cl:
                    lv = lit_val(lit)
                    if lv is True:
                        sat = True
                        break
                    elif lv is None:
                        unset.append(lit)
                if sat:
                    continue
                if not unset:
                    return cl
                if len(unset) == 1:
                    u = unset[0]
                    v = abs(u)
                    assign[v] = (u > 0)
                    level[v] = dl
                    reason[v] = cl
                    trail.append(v)
                    changed = True
        return None

    dl = 0
    while True:
        confl = propagate(dl)
        if confl is not None:
            conflicts += 1
            if dl == 0 or conflicts >= max_conflicts:
                return False, None, conflicts
            # 1-UIP resolution along current decision level
            learnt = list(confl)
            cur_lvl_lits = lambda cl: [l for l in cl if level.get(abs(l), 0) == dl]
            t_idx = len(trail) - 1
            while len(cur_lvl_lits(learnt)) > 1 and t_idx >= 0:
                v = trail[t_idx]
                t_idx -= 1
                if reason.get(v) is not None and any(abs(l) == v for l in learnt):
                    res_cl = reason[v]
                    learnt = list({l for l in learnt + res_cl if abs(l) != v})
            db.append(learnt)
            other_lvls = [level.get(abs(l), 0) for l in learnt if level.get(abs(l), 0) < dl]
            bt_lvl = max(other_lvls) if other_lvls else 0
            while trail and level[trail[-1]] > bt_lvl:
                v = trail.pop()
                del assign[v]
                del level[v]
                del reason[v]
            dl = bt_lvl
        else:
            if len(assign) == n_vars:
                return True, dict(assign), conflicts
            # VSIDS-lite: pick unassigned var with highest occurrence in recent/all clauses
            counts = {}
            for cl in db[-min(len(db), 60) :]:
                for lit in cl:
                    v = abs(lit)
                    if v not in assign:
                        counts[v] = counts.get(v, 0) + 1
            pick = max(counts, key=counts.get) if counts else next(v for v in range(1, n_vars + 1) if v not in assign)
            dl += 1
            assign[pick] = True
            level[pick] = dl
            reason[pick] = None
            trail.append(pick)


def gen_random_ksat(n_vars: int, m_clauses: int, k: int, rng: random.Random):
    clauses = []
    for _ in range(m_clauses):
        vs = rng.sample(range(1, n_vars + 1), k)
        clauses.append([v if rng.random() < 0.5 else -v for v in vs])
    return clauses


def gen_pigeonhole(pigeons: int, holes: int):
    # Var(p, h) = p * holes + h + 1
    n_vars = pigeons * holes
    clauses = []
    for p in range(pigeons):
        clauses.append([p * holes + h + 1 for h in range(holes)])
    for h in range(holes):
        for p1 in range(pigeons):
            for p2 in range(p1 + 1, pigeons):
                clauses.append([-(p1 * holes + h + 1), -(p2 * holes + h + 1)])
    return n_vars, clauses


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139)):
    results = {}

    # Regime 1: 2-SAT (n=60, m=75)
    t_tarjan, t_dpll, t_cdcl, t_walk = [], [], [], []
    sat_cnt = 0
    for s in seeds:
        rng = random.Random(s)
        cl = gen_random_ksat(60, 75, 2, rng)
        t0 = time.perf_counter(); ok, mod = solve_2sat_tarjan(60, cl); t_tarjan.append((time.perf_counter() - t0) * 1000)
        if ok: sat_cnt += 1; assert verify_model(cl, mod)
        t0 = time.perf_counter(); ok2, _, _ = solve_dpll(60, cl); t_dpll.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter(); ok3, _, _ = solve_cdcl(60, cl); t_cdcl.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter(); _, _, _ = solve_walksat(60, cl, max_flips=1500, seed=s); t_walk.append((time.perf_counter() - t0) * 1000)
        assert ok == ok2 == ok3
    results["random_2sat_n60"] = {
        "sat_rate": sat_cnt / len(seeds),
        "Tarjan-2SAT_ms": round(float(np.median(t_tarjan)), 3),
        "DPLL_ms": round(float(np.median(t_dpll)), 3),
        "CDCL_ms": round(float(np.median(t_cdcl)), 3),
        "WalkSAT_ms": round(float(np.median(t_walk)), 3),
    }

    # Regime 2: Phase-Transition 3-SAT (n=26, m=110, alpha~4.23)
    t_dpll, t_cdcl, t_walk, walk_hits, sat3 = [], [], [], 0, 0
    for s in seeds:
        rng = random.Random(s)
        cl = gen_random_ksat(26, 110, 3, rng)
        t0 = time.perf_counter(); ok_d, mod_d, _ = solve_dpll(26, cl); t_dpll.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter(); ok_c, mod_c, _ = solve_cdcl(26, cl); t_cdcl.append((time.perf_counter() - t0) * 1000)
        assert ok_d == ok_c
        if ok_d:
            sat3 += 1
            assert verify_model(cl, mod_d) and verify_model(cl, mod_c)
        t0 = time.perf_counter(); ok_w, mod_w, _ = solve_walksat(26, cl, max_flips=2500, seed=s); t_walk.append((time.perf_counter() - t0) * 1000)
        if ok_w:
            assert verify_model(cl, mod_w)
            walk_hits += 1
    results["phase_transition_3sat"] = {
        "sat_rate": sat3 / len(seeds),
        "walksat_sat_recall": round(walk_hits / max(sat3, 1), 3),
        "DPLL_ms": round(float(np.median(t_dpll)), 3),
        "CDCL_ms": round(float(np.median(t_cdcl)), 3),
        "WalkSAT_ms": round(float(np.median(t_walk)), 3),
    }

    # Regime 3: Pigeonhole UNSAT (PHP 5->4)
    nv, php_cl = gen_pigeonhole(5, 4)
    t0 = time.perf_counter(); ok_d, _, dec_d = solve_dpll(nv, php_cl); dt_d = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter(); ok_c, _, conf_c = solve_cdcl(nv, php_cl); dt_c = (time.perf_counter() - t0) * 1000
    assert not ok_d and not ok_c
    results["pigeonhole_5_4_unsat"] = {
        "DPLL_ms": round(dt_d, 3),
        "DPLL_decisions": dec_d,
        "CDCL_ms": round(dt_c, 3),
        "CDCL_conflicts": conf_c,
    }
    return results, list(seeds)


def plot_results(results: dict, n_seeds: int, out_png: Path):
    colors = {"Tarjan-2SAT": "#009E73", "DPLL": "#0072B2", "CDCL": "#CC79A7", "WalkSAT": "#E69F00"}
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8), dpi=150)

    # Panel 1: 2-SAT
    m1 = ["Tarjan-2SAT", "DPLL", "CDCL", "WalkSAT"]
    v1 = [results["random_2sat_n60"][f"{m}_ms"] for m in m1]
    axes[0].bar(m1, v1, color=[colors[m] for m in m1], alpha=0.92)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Median Runtime (ms, log)")
    axes[0].set_title(f"Random 2-SAT (n=60, m=75, n={n_seeds})")
    axes[0].grid(axis="y", which="both", alpha=0.3)

    # Panel 2: Phase-Transition 3-SAT
    m2 = ["DPLL", "CDCL", "WalkSAT"]
    v2 = [results["phase_transition_3sat"][f"{m}_ms"] for m in m2]
    axes[1].bar(m2, v2, color=[colors[m] for m in m2], alpha=0.92)
    axes[1].set_yscale("log")
    axes[1].set_ylabel("Median Runtime (ms, log)")
    axes[1].set_title("Phase-Transition 3-SAT (n=26, m=110)")
    axes[1].grid(axis="y", which="both", alpha=0.3)

    # Panel 3: Pigeonhole UNSAT (PHP 5->4)
    m3 = ["DPLL", "CDCL"]
    v3 = [results["pigeonhole_5_4_unsat"][f"{m}_ms"] for m in m3]
    bars = axes[2].bar(m3, v3, color=[colors[m] for m in m3], alpha=0.92)
    axes[2].set_ylabel("Runtime to Prove UNSAT (ms)")
    axes[2].set_title("Pigeonhole UNSAT Proof (PHP 5→4)")
    axes[2].grid(axis="y", alpha=0.3)
    for b, val in zip(bars, v3):
        axes[2].text(b.get_x() + b.get_width() / 2, val + max(v3) * 0.03, f"{val:.1f} ms", ha="center", fontsize=9)

    fig.suptitle("Boolean SAT Solver Benchmark: Tarjan 2-SAT vs DPLL vs CDCL (1-UIP) vs WalkSAT", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(results, len(seeds), root / "assets" / "benchmark.png")
    print("P04 done")


if __name__ == "__main__":
    main()
