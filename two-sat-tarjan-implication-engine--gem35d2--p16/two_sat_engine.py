#!/usr/bin/env python3
"""Linear-time Iterative Tarjan SCC 2-SAT Solver with Conflict-Cycle Witness Extraction."""
import argparse, random, time
from collections import deque

class TwoSATSolver:
    """Variables are 0..n-1. Literal encoding: 2*v for +v, 2*v+1 for ~v."""
    def __init__(self, num_vars):
        if num_vars < 0:
            raise ValueError("num_vars must be non-negative")
        self.n = num_vars
        self.adj = [[] for _ in range(2 * num_vars)]
        self.clauses = []

    def _lit(self, var, is_true):
        if not (0 <= var < self.n):
            raise ValueError(f"Variable {var} out of range [0, {self.n - 1}]")
        return 2 * var if is_true else 2 * var + 1

    def add_clause(self, u, u_val, v, v_val):
        """Add clause (u == u_val) OR (v == v_val)."""
        lu = self._lit(u, u_val)
        lv = self._lit(v, v_val)
        self.adj[lu ^ 1].append(lv)
        self.adj[lv ^ 1].append(lu)
        self.clauses.append((u, u_val, v, v_val))

    def _tarjan_scc_iterative(self):
        N = 2 * self.n
        index = 0
        disc = [-1] * N
        low = [0] * N
        on_stack = [False] * N
        st = []
        comp = [-1] * N
        comp_id = 0

        for start in range(N):
            if disc[start] != -1:
                continue
            call_stack = [(start, 0)]
            disc[start] = low[start] = index
            index += 1
            st.append(start)
            on_stack[start] = True
            while call_stack:
                u, ni = call_stack[-1]
                if ni < len(self.adj[u]):
                    call_stack[-1] = (u, ni + 1)
                    w = self.adj[u][ni]
                    if disc[w] == -1:
                        disc[w] = low[w] = index
                        index += 1
                        st.append(w)
                        on_stack[w] = True
                        call_stack.append((w, 0))
                    elif on_stack[w]:
                        if disc[w] < low[u]:
                            low[u] = disc[w]
                else:
                    call_stack.pop()
                    if call_stack:
                        parent = call_stack[-1][0]
                        if low[u] < low[parent]:
                            low[parent] = low[u]
                    if low[u] == disc[u]:
                        while True:
                            w = st.pop()
                            on_stack[w] = False
                            comp[w] = comp_id
                            if w == u:
                                break
                        comp_id += 1
        return comp

    def _shortest_path(self, src, dst):
        prev = {src: -1}
        q = deque([src])
        while q:
            u = q.popleft()
            if u == dst:
                path = []
                cur = dst
                while cur != -1:
                    path.append(cur)
                    cur = prev[cur]
                return path[::-1]
            for w in self.adj[u]:
                if w not in prev:
                    prev[w] = u
                    q.append(w)
        return []

    def solve(self):
        comp = self._tarjan_scc_iterative()
        assignment = [False] * self.n
        for v in range(self.n):
            if comp[2 * v] == comp[2 * v + 1]:
                p1 = self._shortest_path(2 * v, 2 * v + 1)
                p2 = self._shortest_path(2 * v + 1, 2 * v)
                return False, None, {"conflict_var": v, "pos_to_neg": p1, "neg_to_pos": p2}
            # Tarjan emits components in reverse topological order:
            # comp[2*v] < comp[2*v+1] means +v is reachable from ~v (i.e. +v is later in topo order -> True).
            assignment[v] = comp[2 * v] < comp[2 * v + 1]
        return True, assignment, None

    def verify_assignment(self, assignment):
        if assignment is None or len(assignment) != self.n:
            return False
        for u, uv, v, vv in self.clauses:
            if not ((assignment[u] == uv) or (assignment[v] == vv)):
                return False
        return True

def brute_force_sat(n, clauses):
    for mask in range(1 << n):
        ok = True
        for u, uv, v, vv in clauses:
            bu = bool((mask >> u) & 1)
            bv = bool((mask >> v) & 1)
            if not ((bu == uv) or (bv == vv)):
                ok = False
                break
        if ok:
            return True
    return False

def self_test():
    # Edge cases: n=0 and n=1 self-contradiction
    s0 = TwoSATSolver(0)
    ok0, a0, w0 = s0.solve()
    assert ok0 and a0 == [] and w0 is None and s0.verify_assignment(a0)
    s1 = TwoSATSolver(1)
    s1.add_clause(0, True, 0, True)
    s1.add_clause(0, False, 0, False)
    ok1, a1, w1 = s1.solve()
    assert (not ok1) and a1 is None and w1["conflict_var"] == 0
    rng = random.Random(3516)
    sat_cnt = 0
    unsat_cnt = 0
    for _ in range(1000):
        n = rng.randint(2, 8)
        m = rng.randint(1, 2 * n + 2)
        solver = TwoSATSolver(n)
        for _ in range(m):
            u = rng.randrange(n)
            v = rng.randrange(n)
            solver.add_clause(u, rng.choice([True, False]), v, rng.choice([True, False]))
        ok, asgn, witness = solver.solve()
        oracle = brute_force_sat(n, solver.clauses)
        assert ok == oracle, f"Oracle mismatch: got {ok}, expected {oracle}"
        if ok:
            assert solver.verify_assignment(asgn)
            sat_cnt += 1
        else:
            assert witness is not None and len(witness["pos_to_neg"]) >= 2 and len(witness["neg_to_pos"]) >= 2
            unsat_cnt += 1
    # Linear-time stress test on 10,000 variables
    t0 = time.perf_counter()
    big = TwoSATSolver(10000)
    for i in range(9999):
        big.add_clause(i, False, i + 1, True)
    big.add_clause(0, True, 0, True)
    ok_big, asgn_big, _ = big.solve()
    elapsed = time.perf_counter() - t0
    assert ok_big and big.verify_assignment(asgn_big) and all(asgn_big)
    print(f"2-SAT Engine --self-test: 1000/1000 oracle checks PASSED (SAT={sat_cnt}, UNSAT={unsat_cnt}); 10k-var stress PASSED in {elapsed:.3f}s")

def main():
    ap = argparse.ArgumentParser(description="Iterative Tarjan SCC 2-SAT Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        ap.print_help()

if __name__ == "__main__":
    main()
