"""Community Detection: Louvain Modularity, Async Label Propagation, Girvan-Newman, Spectral Bisection."""
from collections import Counter, deque
import math
import numpy as np

def generate_sbm(n_per_block: int, n_blocks: int, p_in: float, p_out: float, seed: int) -> tuple[list[list[int]], list[int]]:
    rng = np.random.default_rng(seed)
    n = n_per_block * n_blocks
    adj = [[] for _ in range(n)]
    labels = [i // n_per_block for i in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            p = p_in if labels[i] == labels[j] else p_out
            if rng.random() < p:
                adj[i].append(j)
                adj[j].append(i)
    return adj, labels

def modularity(adj: list[list[int]], labels: list[int]) -> float:
    n = len(adj)
    deg = [len(adj[i]) for i in range(n)]
    m2 = float(sum(deg))
    if m2 <= 0:
        return 0.0
    in_deg: dict[int, float] = {}
    tot_deg: dict[int, float] = {}
    for i in range(n):
        ci = labels[i]
        tot_deg[ci] = tot_deg.get(ci, 0.0) + deg[i]
        for j in adj[i]:
            if labels[j] == ci:
                in_deg[ci] = in_deg.get(ci, 0.0) + 1.0
    q = 0.0
    for c, dc in tot_deg.items():
        q += (in_deg.get(c, 0.0) / m2) - (dc / m2) ** 2
    return q

def nmi_score(true_labels: list[int], pred_labels: list[int]) -> float:
    n = len(true_labels)
    if n == 0:
        return 1.0
    ct = Counter(true_labels)
    cp = Counter(pred_labels)
    joint = Counter(zip(true_labels, pred_labels))
    mi = 0.0
    for (t, p), c in joint.items():
        mi += (c / n) * math.log((c * n) / (ct[t] * cp[p]) + 1e-15)
    ht = -sum((c / n) * math.log(c / n) for c in ct.values())
    hp = -sum((c / n) * math.log(c / n) for c in cp.values())
    if ht + hp <= 1e-12:
        return 1.0
    return max(0.0, min(1.0, 2.0 * mi / (ht + hp)))

def louvain_detect(adj: list[list[int]], seed: int = 0, max_passes: int = 15) -> list[int]:
    n = len(adj)
    if n == 0:
        return []
    rng = np.random.default_rng(seed)
    deg = [len(adj[i]) for i in range(n)]
    m2 = float(sum(deg))
    if m2 <= 0:
        return list(range(n))
    comm = list(range(n))
    tot = list(deg)
    nodes = list(range(n))
    for _ in range(max_passes):
        moved = False
        rng.shuffle(nodes)
        for u in nodes:
            cu = comm[u]
            ku = deg[u]
            tot[cu] -= ku
            neigh_c = Counter(comm[v] for v in adj[u])
            best_c = cu
            best_gain = neigh_c.get(cu, 0) - (tot[cu] * ku) / m2
            for c, k_in in neigh_c.items():
                gain = k_in - (tot[c] * ku) / m2
                if gain > best_gain + 1e-12:
                    best_gain = gain
                    best_c = c
            comm[u] = best_c
            tot[best_c] += ku
            if best_c != cu:
                moved = True
        if not moved:
            break
    remap = {c: idx for idx, c in enumerate(sorted(set(comm)))}
    return [remap[c] for c in comm]

def label_propagation_detect(adj: list[list[int]], seed: int = 0, max_iter: int = 40) -> list[int]:
    n = len(adj)
    rng = np.random.default_rng(seed)
    labels = list(range(n))
    order = list(range(n))
    for _ in range(max_iter):
        changed = False
        rng.shuffle(order)
        for u in order:
            if not adj[u]:
                continue
            counts = Counter(labels[v] for v in adj[u])
            max_c = max(counts.values())
            cands = [c for c, cnt in counts.items() if cnt == max_c]
            new_l = int(rng.choice(cands))
            if new_l != labels[u]:
                labels[u] = new_l
                changed = True
        if not changed:
            break
    remap = {c: idx for idx, c in enumerate(sorted(set(labels)))}
    return [remap[c] for c in labels]

def _edge_betweenness(adj: list[set[int]]) -> dict[tuple[int, int], float]:
    n = len(adj)
    eb: dict[tuple[int, int], float] = {}
    for s in range(n):
        stack = []
        pred = [[] for _ in range(n)]
        sigma = [0.0] * n
        sigma[s] = 1.0
        dist = [-1] * n
        dist[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta = [0.0] * n
        while stack:
            w = stack.pop()
            for v in pred[w]:
                c = (sigma[v] / max(sigma[w], 1e-12)) * (1.0 + delta[w])
                e = (v, w) if v < w else (w, v)
                eb[e] = eb.get(e, 0.0) + c
                delta[v] += c
    return eb

def _components(adj: list[set[int]]) -> list[int]:
    n = len(adj)
    comp = [-1] * n
    cid = 0
    for i in range(n):
        if comp[i] != -1:
            continue
        q = deque([i])
        comp[i] = cid
        while q:
            u = q.popleft()
            for v in adj[u]:
                if comp[v] == -1:
                    comp[v] = cid
                    q.append(v)
        cid += 1
    return comp

def girvan_newman_detect(adj: list[list[int]], max_splits: int = 8) -> list[int]:
    n = len(adj)
    if n == 0:
        return []
    g = [set(nbrs) for nbrs in adj]
    best_labels = _components(g)
    best_q = modularity(adj, best_labels)
    splits = 0
    prev_k = len(set(best_labels))
    while splits < max_splits:
        eb = _edge_betweenness(g)
        if not eb:
            break
        u, v = max(eb.items(), key=lambda kv: kv[1])[0]
        g[u].discard(v)
        g[v].discard(u)
        cur = _components(g)
        cur_k = len(set(cur))
        if cur_k > prev_k:
            splits += 1
            prev_k = cur_k
        q = modularity(adj, cur)
        if q > best_q + 1e-9:
            best_q = q
            best_labels = cur
    return best_labels

def spectral_modularity_detect(adj: list[list[int]], k: int = 3, seed: int = 0) -> list[int]:
    n = len(adj)
    if n == 0:
        return []
    A = np.zeros((n, n), dtype=float)
    for i, nbrs in enumerate(adj):
        for j in nbrs:
            A[i, j] = 1.0
    d = A.sum(axis=1)
    m2 = max(float(d.sum()), 1.0)
    B = A - np.outer(d, d) / m2
    vals, vecs = np.linalg.eigh(B)
    top_k = max(1, min(k - 1, n - 1))
    emb = vecs[:, -top_k:]
    rng = np.random.default_rng(seed)
    centers = emb[rng.choice(n, size=min(k, n), replace=False)].copy()
    labels = np.zeros(n, dtype=int)
    for _ in range(25):
        dists = np.sum((emb[:, None, :] - centers[None, :, :]) ** 2, axis=2)
        new_l = np.argmin(dists, axis=1)
        if np.array_equal(new_l, labels):
            break
        labels = new_l
        for c in range(len(centers)):
            pts = emb[labels == c]
            if len(pts) > 0:
                centers[c] = pts.mean(axis=0)
    return labels.tolist()
