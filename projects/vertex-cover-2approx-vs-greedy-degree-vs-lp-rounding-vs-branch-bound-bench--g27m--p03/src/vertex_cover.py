from collections import deque
import random

def is_valid_cover(n, edges, cover):
    cset = set(cover)
    return all((u in cset or v in cset) for u, v in edges)

def vc_2approx_matching(n, edges):
    covered = set()
    for u, v in edges:
        if u != v and u not in covered and v not in covered:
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
    # Pure half-integral LP relaxation via bipartite double cover + Konig's theorem (no asymmetric post-minimalization)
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
    c_left = {u for u in range(n) if not vis_l[u]}
    c_right = {v for v in range(n) if vis_r[v]}
    return c_left | c_right

def vc_exact_branch_bound(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    best = list(range(n))

    def lower_bound_matching(active):
        used = set()
        m = 0
        for u in active:
            if u in used:
                continue
            for v in adj[u]:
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
        if len(chosen) + lower_bound_matching(active) >= len(best):
            return
        u = max(active, key=lambda x: sum(1 for v in adj[x] if v in active))
        nbrs = [v for v in adj[u] if v in active]
        solve(active - {u}, chosen + [u])
        if len(chosen) + len(nbrs) < len(best):
            solve(active - {u} - set(nbrs), chosen + nbrs)

    solve(set(range(n)), [])
    return set(best)

def gen_erdos_renyi(n, p, seed):
    rng = random.Random(seed)
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
    return n, edges

def gen_barabasi_albert(n, m, seed):
    rng = random.Random(seed)
    edges = []
    deg = [0] * n
    for i in range(m + 1):
        for j in range(i + 1, m + 1):
            edges.append((i, j)); deg[i] += 1; deg[j] += 1
    for i in range(m + 1, n):
        targets = set()
        pool = [u for u in range(i) for _ in range(max(1, deg[u]))]
        while len(targets) < m:
            targets.add(rng.choice(pool))
        for t in targets:
            edges.append((i, t)); deg[i] += 1; deg[t] += 1
    return n, edges

def gen_adversarial_greedy_trap(k=12):
    # True Greedy-Degree Trap (Chvatal bipartite construction):
    # Right side (nodes 0..k-1) is the OPT cover of size k.
    # For each d = 2..k, partition the k right-side vertices into floor(k/d) disjoint groups of size d;
    # create one left-side vertex per group (degree d). Each right-side vertex gets degree <= H_k - 1 < k,
    # so Greedy picks left-side vertices of degree k, k-1, ... (total sum_{d=2}^k floor(k/d) ~ k ln k > k)!
    # Number left-side vertices FIRST (0..L-1) so ties also favor left-side trap vertices.
    left_blocks = []
    for d in range(k, 1, -1):
        n_groups = k // d
        for g in range(n_groups):
            left_blocks.append(list(range(g * d, (g + 1) * d)))
    L = len(left_blocks)
    edges = []
    for li, grp in enumerate(left_blocks):
        for r_off in grp:
            edges.append((li, L + r_off))
    return L + k, edges
