"""2-SAT Solvers: Tarjan Iterative SCC, Kosaraju SCC, Papadimitriou Random Walk, and DPLL."""
from __future__ import annotations
import random
from typing import List, Optional, Tuple

# Clause (a, b) with 1-based signed literals: +k means x_k=True, -k means x_k=False
Clause = Tuple[int, int]


def _lit_to_node(lit: int) -> int:
    v = abs(lit) - 1
    return 2 * v if lit > 0 else 2 * v + 1


def _build_implication_graph(n: int, clauses: List[Clause]):
    adj: List[List[int]] = [[] for _ in range(2 * n)]
    radj: List[List[int]] = [[] for _ in range(2 * n)]
    for a, b in clauses:
        na, nb = _lit_to_node(a), _lit_to_node(b)
        adj[na ^ 1].append(nb)
        adj[nb ^ 1].append(na)
        radj[nb].append(na ^ 1)
        radj[na].append(nb ^ 1)
    return adj, radj


def verify_assignment(clauses: List[Clause], assign: List[bool]) -> bool:
    for a, b in clauses:
        va = assign[abs(a) - 1] if a > 0 else (not assign[abs(a) - 1])
        vb = assign[abs(b) - 1] if b > 0 else (not assign[abs(b) - 1])
        if not (va or vb):
            return False
    return True


def solve_tarjan_scc(n: int, clauses: List[Clause]) -> Optional[List[bool]]:
    adj, _ = _build_implication_graph(n, clauses)
    m = 2 * n
    index = [-1] * m
    low = [0] * m
    on_stack = [False] * m
    st: List[int] = []
    comp = [-1] * m
    comp_cnt = 0
    timer = 0

    for start in range(m):
        if index[start] != -1:
            continue
        call_stack = [(start, 0)]
        index[start] = low[start] = timer
        timer += 1
        st.append(start)
        on_stack[start] = True
        while call_stack:
            u, it = call_stack[-1]
            if it < len(adj[u]):
                call_stack[-1] = (u, it + 1)
                v = adj[u][it]
                if index[v] == -1:
                    index[v] = low[v] = timer
                    timer += 1
                    st.append(v)
                    on_stack[v] = True
                    call_stack.append((v, 0))
                elif on_stack[v] and index[v] < low[u]:
                    low[u] = index[v]
            else:
                call_stack.pop()
                if low[u] == index[u]:
                    while True:
                        w = st.pop()
                        on_stack[w] = False
                        comp[w] = comp_cnt
                        if w == u:
                            break
                    comp_cnt += 1
                if call_stack:
                    p = call_stack[-1][0]
                    if low[u] < low[p]:
                        low[p] = low[u]

    assign = [False] * n
    for i in range(n):
        if comp[2 * i] == comp[2 * i + 1]:
            return None
        # Tarjan assigns SCCs in reverse topological order: smaller comp_id means later in topo order
        assign[i] = comp[2 * i] < comp[2 * i + 1]
    return assign


def solve_kosaraju_scc(n: int, clauses: List[Clause]) -> Optional[List[bool]]:
    adj, radj = _build_implication_graph(n, clauses)
    m = 2 * n
    vis = [False] * m
    order: List[int] = []
    for start in range(m):
        if vis[start]:
            continue
        stack = [(start, 0)]
        vis[start] = True
        while stack:
            u, it = stack[-1]
            if it < len(adj[u]):
                stack[-1] = (u, it + 1)
                v = adj[u][it]
                if not vis[v]:
                    vis[v] = True
                    stack.append((v, 0))
            else:
                stack.pop()
                order.append(u)

    comp = [-1] * m
    cid = 0
    for start in reversed(order):
        if comp[start] != -1:
            continue
        stack = [start]
        comp[start] = cid
        while stack:
            u = stack.pop()
            for v in radj[u]:
                if comp[v] == -1:
                    comp[v] = cid
                    stack.append(v)
        cid += 1

    assign = [False] * n
    for i in range(n):
        if comp[2 * i] == comp[2 * i + 1]:
            return None
        # Kosaraju assigns SCCs in topological order: larger comp_id means later
        assign[i] = comp[2 * i] > comp[2 * i + 1]
    return assign


def solve_papadimitriou(n: int, clauses: List[Clause], max_steps: Optional[int] = None, seed: int = 7) -> Optional[List[bool]]:
    """Monte-Carlo random walk 2-SAT solver (one-sided error on UNSAT)."""
    rng = random.Random(seed)
    assign = [rng.choice([False, True]) for _ in range(n)]
    limit = max_steps if max_steps is not None else max(500, 4 * n * n)
    for _ in range(limit):
        unsat = []
        for a, b in clauses:
            va = assign[abs(a) - 1] if a > 0 else (not assign[abs(a) - 1])
            vb = assign[abs(b) - 1] if b > 0 else (not assign[abs(b) - 1])
            if not (va or vb):
                unsat.append((a, b))
        if not unsat:
            return assign
        a, b = rng.choice(unsat)
        pick = rng.choice((a, b))
        assign[abs(pick) - 1] = not assign[abs(pick) - 1]
    return None


def solve_dpll(n: int, clauses: List[Clause]) -> Optional[List[bool]]:
    """Unit-propagation DPLL solver for 2-SAT."""
    adj_clauses: List[List[int]] = [[] for _ in range(n + 1)]
    for idx, (a, b) in enumerate(clauses):
        adj_clauses[abs(a)].append(idx)
        if abs(b) != abs(a):
            adj_clauses[abs(b)].append(idx)

    assign: List[Optional[bool]] = [None] * n

    def propagate(lit: int, trail: List[int]) -> bool:
        queue = [lit]
        while queue:
            cur = queue.pop()
            var = abs(cur) - 1
            val = cur > 0
            if assign[var] is not None:
                if assign[var] != val:
                    return False
                continue
            assign[var] = val
            trail.append(var)
            for ci in adj_clauses[var + 1]:
                a, b = clauses[ci]
                va = None if assign[abs(a) - 1] is None else (assign[abs(a) - 1] if a > 0 else not assign[abs(a) - 1])
                vb = None if assign[abs(b) - 1] is None else (assign[abs(b) - 1] if b > 0 else not assign[abs(b) - 1])
                if va is True or vb is True:
                    continue
                if va is False and vb is False:
                    return False
                if va is False and vb is None:
                    queue.append(b)
                elif vb is False and va is None:
                    queue.append(a)
        return True

    def search() -> bool:
        var = -1
        for i in range(n):
            if assign[i] is None:
                var = i
                break
        if var == -1:
            return True
        for val_lit in (var + 1, -(var + 1)):
            trail: List[int] = []
            if propagate(val_lit, trail) and search():
                return True
            for v in trail:
                assign[v] = None
        return False

    if search():
        return [bool(x) for x in assign]
    return None
