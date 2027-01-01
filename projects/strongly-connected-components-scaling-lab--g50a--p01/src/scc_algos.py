"""Four Strongly Connected Components (SCC) algorithms for directed graphs (V2 hardened)."""

from collections import deque


def _normalize_adj(n: int, edges) -> list[list[int]]:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        if isinstance(u, bool) or isinstance(v, bool) or not isinstance(u, int) or not isinstance(v, int):
            raise ValueError(f"Edge endpoints ({u!r}, {v!r}) must be integers")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Edge ({u}, {v}) out of range [0, {n})")
        adj[u].append(v)
    return adj


def canonicalize_sccs(sccs: list[list[int]]) -> list[list[int]]:
    return sorted([sorted(comp) for comp in sccs], key=lambda c: (c[0], len(c)))


def tarjan_scc(n: int, edges) -> list[list[int]]:
    """Iterative Tarjan's SCC algorithm — O(V + E)."""
    adj = _normalize_adj(n, edges)
    index = [-1] * n
    lowlink = [0] * n
    on_stack = [False] * n
    stack: list[int] = []
    cur_idx = 0
    sccs: list[list[int]] = []

    for start in range(n):
        if index[start] != -1:
            continue
        call_stack: list[tuple[int, int]] = [(start, 0)]
        index[start] = lowlink[start] = cur_idx
        cur_idx += 1
        stack.append(start)
        on_stack[start] = True

        while call_stack:
            v, ei = call_stack[-1]
            nbrs = adj[v]
            if ei < len(nbrs):
                call_stack[-1] = (v, ei + 1)
                w = nbrs[ei]
                if index[w] == -1:
                    index[w] = lowlink[w] = cur_idx
                    cur_idx += 1
                    stack.append(w)
                    on_stack[w] = True
                    call_stack.append((w, 0))
                elif on_stack[w]:
                    if index[w] < lowlink[v]:
                        lowlink[v] = index[w]
            else:
                call_stack.pop()
                if call_stack:
                    parent = call_stack[-1][0]
                    if lowlink[v] < lowlink[parent]:
                        lowlink[parent] = lowlink[v]
                if lowlink[v] == index[v]:
                    comp: list[int] = []
                    while True:
                        w = stack.pop()
                        on_stack[w] = False
                        comp.append(w)
                        if w == v:
                            break
                    sccs.append(comp)
    return canonicalize_sccs(sccs)


def kosaraju_scc(n: int, edges) -> list[list[int]]:
    """Iterative Kosaraju-Sharir two-pass SCC algorithm — O(V + E)."""
    edge_list = list(edges)
    adj = _normalize_adj(n, edge_list)
    radj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edge_list:
        radj[v].append(u)

    visited = [False] * n
    order: list[int] = []
    for start in range(n):
        if visited[start]:
            continue
        visited[start] = True
        st: list[tuple[int, int]] = [(start, 0)]
        while st:
            v, ei = st[-1]
            nbrs = adj[v]
            if ei < len(nbrs):
                st[-1] = (v, ei + 1)
                w = nbrs[ei]
                if not visited[w]:
                    visited[w] = True
                    st.append((w, 0))
            else:
                st.pop()
                order.append(v)

    visited2 = [False] * n
    sccs: list[list[int]] = []
    for start in reversed(order):
        if visited2[start]:
            continue
        visited2[start] = True
        comp: list[int] = []
        q = [start]
        while q:
            v = q.pop()
            comp.append(v)
            for w in radj[v]:
                if not visited2[w]:
                    visited2[w] = True
                    q.append(w)
        sccs.append(comp)
    return canonicalize_sccs(sccs)


def gabow_scc(n: int, edges) -> list[list[int]]:
    """Iterative path-based Cheriyan-Mehlhorn / Gabow SCC algorithm — O(V + E)."""
    adj = _normalize_adj(n, edges)
    preorder = [-1] * n
    assigned = [False] * n
    S: list[int] = []
    P: list[int] = []
    cur = 0
    sccs: list[list[int]] = []

    for start in range(n):
        if preorder[start] != -1:
            continue
        preorder[start] = cur
        cur += 1
        S.append(start)
        P.append(start)
        call_stack: list[tuple[int, int]] = [(start, 0)]
        while call_stack:
            v, ei = call_stack[-1]
            nbrs = adj[v]
            if ei < len(nbrs):
                call_stack[-1] = (v, ei + 1)
                w = nbrs[ei]
                if preorder[w] == -1:
                    preorder[w] = cur
                    cur += 1
                    S.append(w)
                    P.append(w)
                    call_stack.append((w, 0))
                elif not assigned[w]:
                    pw = preorder[w]
                    while P and preorder[P[-1]] > pw:
                        P.pop()
            else:
                call_stack.pop()
                if P and P[-1] == v:
                    P.pop()
                    comp: list[int] = []
                    while True:
                        w = S.pop()
                        assigned[w] = True
                        comp.append(w)
                        if w == v:
                            break
                    sccs.append(comp)
    return canonicalize_sccs(sccs)


def naive_bfs_scc(n: int, edges) -> list[list[int]]:
    """Naive mutual-reachability BFS SCC algorithm — O(V * (V + E))."""
    edge_list = list(edges)
    adj = _normalize_adj(n, edge_list)
    radj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edge_list:
        radj[v].append(u)

    assigned = [False] * n
    sccs: list[list[int]] = []
    for start in range(n):
        if assigned[start]:
            continue
        fwd = {start}
        q = deque([start])
        while q:
            u = q.popleft()
            for w in adj[u]:
                if not assigned[w] and w not in fwd:
                    fwd.add(w)
                    q.append(w)
        comp = [start]
        seen = {start}
        q = deque([start])
        while q:
            u = q.popleft()
            for w in radj[u]:
                if w in fwd and w not in seen:
                    seen.add(w)
                    comp.append(w)
                    q.append(w)
        for u in comp:
            assigned[u] = True
        sccs.append(comp)
    return canonicalize_sccs(sccs)
