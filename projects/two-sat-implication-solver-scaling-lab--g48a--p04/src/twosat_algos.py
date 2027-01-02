"""2-SAT Solvers (V2): strict literal validation, iterative DPLL with initial unit propagation."""
from __future__ import annotations
import random
from typing import List, Optional, Tuple

Clause = Tuple[int, int]


def _validate_clauses(n: int, clauses: List[Clause]) -> None:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be non-negative int")
    for a, b in clauses:
        for lit in (a, b):
            if isinstance(lit, bool) or not isinstance(lit, int) or not (1 <= abs(lit) <= n):
                raise ValueError(f"Literal {lit!r} out of valid range 1..{n}")


def _lit_to_node(lit: int) -> int:
    v = abs(lit) - 1
    return 2 * v if lit > 0 else 2 * v + 1


def _build_implication_graph(n: int, clauses: List[Clause]):
    _validate_clauses(n, clauses)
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
    n = len(assign)
    _validate_clauses(n, clauses)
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
        assign[i] = comp[2 * i] > comp[2 * i + 1]
    return assign


def solve_papadimitriou(n: int, clauses: List[Clause], max_steps: Optional[int] = None, seed: int = 7) -> Optional[List[bool]]:
    _validate_clauses(n, clauses)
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


def solve_dpll(n: int, clauses: List[Clause], max_branches: int = 20000) -> Optional[List[bool]]:
    """Stack-safe iterative DPLL with initial unit-clause propagation and branch cap."""
    _validate_clauses(n, clauses)
    adj_clauses: List[List[int]] = [[] for _ in range(n + 1)]
    init_units: List[int] = []
    for idx, (a, b) in enumerate(clauses):
        adj_clauses[abs(a)].append(idx)
        if abs(b) != abs(a):
            adj_clauses[abs(b)].append(idx)
        if a == b:
            init_units.append(a)

    assign: List[Optional[bool]] = [None] * n

    def propagate(seeds: List[int], trail: List[int]) -> bool:
        queue = list(seeds)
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

    init_trail: List[int] = []
    if init_units and not propagate(init_units, init_trail):
        return None

    # Iterative backtracking stack: frames of (var_idx, next_phase, trail_to_undo)
    stack: List[Tuple[int, int, List[int]]] = []
    branches = 0
    cursor = 0

    while True:
        while cursor < n and assign[cursor] is not None:
            cursor += 1
        if cursor == n:
            return [bool(x) for x in assign]
        var = cursor
        placed = False
        for phase, lit in ((0, var + 1), (1, -(var + 1))):
            branches += 1
            if branches > max_branches:
                return None
            trail: List[int] = []
            if propagate([lit], trail):
                stack.append((var, phase + 1, trail))
                placed = True
                break
            for v in trail:
                assign[v] = None
        if placed:
            continue
        # Backtrack
        while stack:
            p_var, next_phase, p_trail = stack.pop()
            for v in p_trail:
                assign[v] = None
            if next_phase == 1:
                branches += 1
                if branches > max_branches:
                    return None
                trail = []
                if propagate([-(p_var + 1)], trail):
                    stack.append((p_var, 2, trail))
                    cursor = p_var + 1
                    placed = True
                    break
                for v in trail:
                    assign[v] = None
        if not placed:
            return None
