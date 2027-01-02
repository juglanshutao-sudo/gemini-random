"""Iterative Strongly Connected Components: Tarjan (1972), Kosaraju, and Gabow (2000) Path-Based."""

from typing import List, Tuple

AdjList = List[List[int]]


def build_directed_adj(n: int, edges: List[Tuple[int, int]]) -> AdjList:
    adj: AdjList = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
    return adj


def tarjan_scc_adj(n: int, adj: AdjList) -> List[List[int]]:
    """Iterative Tarjan's SCC algorithm (O(V + E), immune to recursion limit)."""
    index = [-1] * n
    low = [0] * n
    on_stack = [False] * n
    tarjan_stack: List[int] = []
    cur_idx = 0
    sccs: List[List[int]] = []

    for start in range(n):
        if index[start] != -1:
            continue
        call_stack: List[Tuple[int, int]] = [(start, 0)]
        index[start] = low[start] = cur_idx
        cur_idx += 1
        tarjan_stack.append(start)
        on_stack[start] = True

        while call_stack:
            u, edge_i = call_stack[-1]
            nbrs = adj[u]
            if edge_i < len(nbrs):
                call_stack[-1] = (u, edge_i + 1)
                v = nbrs[edge_i]
                if index[v] == -1:
                    index[v] = low[v] = cur_idx
                    cur_idx += 1
                    tarjan_stack.append(v)
                    on_stack[v] = True
                    call_stack.append((v, 0))
                elif on_stack[v]:
                    if index[v] < low[u]:
                        low[u] = index[v]
            else:
                call_stack.pop()
                if call_stack:
                    parent = call_stack[-1][0]
                    if low[u] < low[parent]:
                        low[parent] = low[u]
                if low[u] == index[u]:
                    comp: List[int] = []
                    while True:
                        w = tarjan_stack.pop()
                        on_stack[w] = False
                        comp.append(w)
                        if w == u:
                            break
                    sccs.append(comp)
    return sccs


def kosaraju_scc_adj(n: int, adj: AdjList) -> List[List[int]]:
    """Iterative Kosaraju-Sharir two-pass SCC algorithm."""
    visited = [False] * n
    order: List[int] = []
    for start in range(n):
        if visited[start]:
            continue
        visited[start] = True
        stack: List[Tuple[int, int]] = [(start, 0)]
        while stack:
            u, i = stack[-1]
            nbrs = adj[u]
            if i < len(nbrs):
                stack[-1] = (u, i + 1)
                v = nbrs[i]
                if not visited[v]:
                    visited[v] = True
                    stack.append((v, 0))
            else:
                stack.pop()
                order.append(u)

    rev: AdjList = [[] for _ in range(n)]
    for u in range(n):
        for v in adj[u]:
            rev[v].append(u)

    visited2 = [False] * n
    sccs: List[List[int]] = []
    for start in reversed(order):
        if visited2[start]:
            continue
        visited2[start] = True
        comp = [start]
        dfs = [start]
        while dfs:
            u = dfs.pop()
            for v in rev[u]:
                if not visited2[v]:
                    visited2[v] = True
                    comp.append(v)
                    dfs.append(v)
        sccs.append(comp)
    return sccs


def gabow_scc_adj(n: int, adj: AdjList) -> List[List[int]]:
    """Iterative Gabow / Cheriyan-Mehlhorn Path-Based SCC algorithm (two stacks S and P)."""
    preorder = [-1] * n
    assigned = [False] * n
    S: List[int] = []
    P: List[int] = []
    counter = 0
    sccs: List[List[int]] = []

    for start in range(n):
        if preorder[start] != -1:
            continue
        preorder[start] = counter
        counter += 1
        S.append(start)
        P.append(start)
        call_stack: List[Tuple[int, int]] = [(start, 0)]

        while call_stack:
            u, i = call_stack[-1]
            nbrs = adj[u]
            if i < len(nbrs):
                call_stack[-1] = (u, i + 1)
                v = nbrs[i]
                if preorder[v] == -1:
                    preorder[v] = counter
                    counter += 1
                    S.append(v)
                    P.append(v)
                    call_stack.append((v, 0))
                elif not assigned[v]:
                    pv = preorder[v]
                    while P and preorder[P[-1]] > pv:
                        P.pop()
            else:
                call_stack.pop()
                if P and P[-1] == u:
                    P.pop()
                    comp: List[int] = []
                    while True:
                        w = S.pop()
                        assigned[w] = True
                        comp.append(w)
                        if w == u:
                            break
                    sccs.append(comp)
    return sccs


def canonical_partition(sccs: List[List[int]]) -> List[Tuple[int, ...]]:
    return sorted(tuple(sorted(c)) for c in sccs)


def verify_condensation_dag(n: int, adj: AdjList, sccs: List[List[int]]) -> bool:
    """Verify every vertex is covered once and condensation graph has no cycles."""
    comp_id = [-1] * n
    for cid, comp in enumerate(sccs):
        for u in comp:
            if comp_id[u] != -1:
                return False
            comp_id[u] = cid
    if any(c == -1 for c in comp_id):
        return False

    k = len(sccs)
    dag_adj = [set() for _ in range(k)]
    indeg = [0] * k
    for u in range(n):
        cu = comp_id[u]
        for v in adj[u]:
            cv = comp_id[v]
            if cu != cv and cv not in dag_adj[cu]:
                dag_adj[cu].add(cv)
                indeg[cv] += 1
    q = [i for i in range(k) if indeg[i] == 0]
    seen = 0
    while q:
        u = q.pop()
        seen += 1
        for v in dag_adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return seen == k
