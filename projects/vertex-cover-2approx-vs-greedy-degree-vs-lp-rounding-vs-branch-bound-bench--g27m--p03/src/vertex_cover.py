from collections import deque
import random

def is_valid_cover(n, edges, cover):
    cset = set(cover)
    return all((u in cset or v in cset) for u, v in edges)

def vc_2approx_matching(n, edges):
    covered = set()
    for u, v in edges:
        if u not in covered and v not in covered:
            covered.add(u)
            covered.add(v)
    return covered

def vc_greedy_degree(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    cover = set()
    while True:
        best_u = -1
        best_deg = 0
        for u in range(n):
            d = len(adj[u])
            if d > best_deg:
                best_deg = d
                best_u = u
        if best_deg == 0:
            break
        cover.add(best_u)
        for v in list(adj[best_u]):
            adj[v].discard(best_u)
        adj[best_u].clear()
    return cover

def _hopcroft_karp(n_left, n_right, adj_left):
    pair_u = [-1] * n_left
    pair_v = [-1] * n_right
    dist = [0] * n_left
    INF = 10**9

    def bfs():
        q = deque()
        found = False
        for u in range(n_left):
            if pair_u[u] == -1:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = INF
        while q:
            u = q.popleft()
            for v in adj_left[u]:
                pu = pair_v[v]
                if pu == -1:
                    found = True
                elif dist[pu] == INF:
                    dist[pu] = dist[u] + 1
                    q.append(pu)
        return found

    def dfs(u):
        for v in adj_left[u]:
            pu = pair_v[v]
            if pu == -1 or (dist[pu] == dist[u] + 1 and dfs(pu)):
                pair_u[u] = v
                pair_v[v] = u
                return True
        dist[u] = INF
        return False

    while bfs():
        for u in range(n_left):
            if pair_u[u] == -1:
                dfs(u)
    return pair_u, pair_v

def vc_lp_nemhauser_trotter(n, edges):
    # Exact half-integral LP relaxation via bipartite double cover + Konig's theorem
    adj_left = [[] for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj_left[u].append(v)
            adj_left[v].append(u)
    pair_u, pair_v = _hopcroft_karp(n, n, adj_left)
    vis_l = [False] * n
    vis_r = [False] * n
    q = deque()
    for u in range(n):
        if pair_u[u] == -1:
            vis_l[u] = True
            q.append(u)
    while q:
        u = q.popleft()
        for v in adj_left[u]:
            if not vis_r[v]:
                vis_r[v] = True
                pu = pair_v[v]
                if pu != -1 and not vis_l[pu]:
                    vis_l[pu] = True
                    q.append(pu)
    # Konig min vertex cover of bipartite double cover: (L \ vis_l) U vis_r
    c_left = {u for u in range(n) if not vis_l[u]}
    c_right = {v for v in range(n) if vis_r[v]}
    # Half-integral LP: x_u = 1 if u in both, 0.5 if in one, 0 if in neither
    # Rounding x_u >= 0.5 => union of c_left and c_right; guaranteed <= 2*OPT and exact on Nemhauser-Trotter kernel!
    cover = c_left | c_right
    # Minimalize redundant vertices (still valid cover)
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    for u in list(cover):
        if all(v in cover for v in adj[u]):
            cover.remove(u)
    return cover

def vc_exact_branch_bound(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    best = list(range(n))

    def lower_bound_matching(active, cur_adj):
        used = set()
        m = 0
        for u in active:
            if u in used:
                continue
            for v in cur_adj[u]:
                if v in active and v not in used:
                    used.add(u)
                    used.add(v)
                    m += 1
                    break
        return m

    def solve(active, chosen):
        nonlocal best
        if len(chosen) >= len(best):
            return
        # Degree-0 and degree-1 reduction
        active = set(active)
        chosen = list(chosen)
        changed = True
        while changed:
            changed = False
            for u in list(active):
                if u not in active:
                    continue
                nbrs = [v for v in adj[u] if v in active]
                if len(nbrs) == 0:
                    active.discard(u)
                elif len(nbrs) == 1:
                    w = nbrs[0]
                    chosen.append(w)
                    active.discard(w)
                    active.discard(u)
                    changed = True
                    if len(chosen) >= len(best):
                        return
        if not active:
            if len(chosen) < len(best):
                best = list(chosen)
            return
        lb = lower_bound_matching(active, adj)
        if len(chosen) + lb >= len(best):
            return
        # Pick highest degree vertex in active
        u = max(active, key=lambda x: sum(1 for v in adj[x] if v in active))
        nbrs = [v for v in adj[u] if v in active]
        # Branch 1: include u
        solve(active - {u}, chosen + [u])
        # Branch 2: exclude u -> must include all neighbors
        if len(chosen) + len(nbrs) < len(best):
            solve(active - {u} - set(nbrs), chosen + nbrs)

    solve(set(range(n)), [])
    return set(best)

def gen_erdos_renyi(n, p, seed):
    rng = random.Random(seed)
    edges = []
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p:
                edges.append((i, j))
    return n, edges

def gen_barabasi_albert(n, m, seed):
    rng = random.Random(seed)
    edges = []
    deg = [0] * n
    for i in range(m + 1):
        for j in range(i + 1, m + 1):
            edges.append((i, j))
            deg[i] += 1
            deg[j] += 1
    for i in range(m + 1, n):
        targets = set()
        pool = [u for u in range(i) for _ in range(max(1, deg[u]))]
        while len(targets) < m:
            targets.add(rng.choice(pool))
        for t in targets:
            edges.append((i, t))
            deg[i] += 1
            deg[t] += 1
    return n, edges

def gen_adversarial_greedy_trap(k=6):
    # Classic bipartite graph where greedy degree fails:
    # Left side has k vertices, Right side has sets of size k/i for i=2..k
    edges = []
    right_id = k
    for d in range(2, k + 1):
        count = k // d
        for _ in range(count):
            for u in range(d):
                edges.append((u, right_id))
            right_id += 1
    return right_id, edges
