"""Community Detection V2: 2-Phase Louvain, Async LPA, k-Free Girvan-Newman, k-Free Spectral Modularity."""
from collections import Counter, deque
import math
import numpy as np

def generate_sbm(block_sizes: list[int], p_in: float, p_out: float, seed: int) -> tuple[list[list[int]], list[int]]:
    rng = np.random.default_rng(seed)
    labels = []
    for b, sz in enumerate(block_sizes):
        labels.extend([b] * sz)
    n = len(labels)
    adj = [[] for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            p = p_in if labels[i] == labels[j] else p_out
            if rng.random() < p:
                adj[i].append(j)
                adj[j].append(i)
    return adj, labels

def modularity(adj: list[list[int]], labels: list[int]) -> float:
    """Exact Newman-Girvan modularity for simple undirected graphs (no self-loops)."""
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
        if c > 0:
            mi += (c / n) * math.log((c * n) / (ct[t] * cp[p]))
    ht = -sum((c / n) * math.log(c / n) for c in ct.values() if c > 0)
    hp = -sum((c / n) * math.log(c / n) for c in cp.values() if c > 0)
    if ht + hp <= 1e-12:
        return 1.0
    return max(0.0, min(1.0, 2.0 * mi / (ht + hp)))

def louvain_detect(adj: list[list[int]], seed: int = 0, max_passes: int = 20) -> list[int]:
    """Full 2-phase Louvain (Blondel et al. 2008): Phase 1 local moves + Phase 2 weighted super-node contraction."""
    n = len(adj)
    if n == 0:
        return []
    # Represent weighted graph as dict[int, float] per node (self-loop stored as w[u][u] = 2 * internal_edges)
    w_adj: list[dict[int, float]] = [{} for _ in range(n)]
    for u, nbrs in enumerate(adj):
        for v in nbrs:
            w_adj[u][v] = w_adj[u].get(v, 0.0) + 1.0
    m2 = sum(sum(d.values()) for d in w_adj)
    if m2 <= 0:
        return list(range(n))

    rng = np.random.default_rng(seed)
    node_to_super = list(range(n))

    for _level in range(10):
        cur_n = len(w_adj)
        deg = [sum(d.values()) for d in w_adj]
        comm = list(range(cur_n))
        tot = list(deg)
        nodes = list(range(cur_n))
        improved_level = False

        for _ in range(max_passes):
            moved = False
            rng.shuffle(nodes)
            for u in nodes:
                cu = comm[u]
                ku = deg[u]
                self_loop = w_adj[u].get(u, 0.0)
                tot[cu] -= ku
                neigh_w: dict[int, float] = {}
                for v, w in w_adj[u].items():
                    if v == u:
                        continue
                    cv = comm[v]
                    neigh_w[cv] = neigh_w.get(cv, 0.0) + w
                best_c = cu
                best_gain = neigh_w.get(cu, 0.0) - (tot[cu] * ku) / m2
                for c, k_in in neigh_w.items():
                    gain = k_in - (tot[c] * ku) / m2
                    if gain > best_gain + 1e-12:
                        best_gain = gain
                        best_c = c
                comm[u] = best_c
                tot[best_c] += ku
                if best_c != cu:
                    moved = True
                    improved_level = True
            if not moved:
                break

        if not improved_level:
            break
        # Phase 2: contract communities into weighted super-nodes
        remap = {c: idx for idx, c in enumerate(sorted(set(comm)))}
        new_n = len(remap)
        if new_n == cur_n:
            break
        node_to_super = [remap[comm[s]] for s in node_to_super]
        new_w: list[dict[int, float]] = [{} for _ in range(new_n)]
        for u in range(cur_n):
            su = remap[comm[u]]
            for v, w in w_adj[u].items():
                sv = remap[comm[v]]
                new_w[su][sv] = new_w[su].get(sv, 0.0) + w
        w_adj = new_w

    final_remap = {c: idx for idx, c in enumerate(sorted(set(node_to_super)))}
    return [final_remap[c] for c in node_to_super]

def label_propagation_detect(adj: list[list[int]], seed: int = 0, max_iter: int = 40) -> list[int]:
    n = len(adj)
    if n == 0:
        return []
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
    """k-free Girvan-Newman divisive clustering up to a fixed split horizon, selecting max modularity."""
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

def _kmeans_pp(emb: np.ndarray, k: int, rng: np.random.Generator, n_init: int = 5) -> np.ndarray:
    n = emb.shape[0]
    best_labels = np.zeros(n, dtype=int)
    best_inertia = float("inf")
    for _ in range(n_init):
        centers = [emb[int(rng.integers(0, n))].copy()]
        for _c in range(1, k):
            d2 = np.min([np.sum((emb - c) ** 2, axis=1) for c in centers], axis=0)
            s = float(d2.sum())
            if s <= 1e-15:
                centers.append(emb[int(rng.integers(0, n))].copy())
            else:
                probs = d2 / s
                centers.append(emb[int(rng.choice(n, p=probs))].copy())
        centers_arr = np.array(centers)
        labels = np.full(n, -1, dtype=int)
        for _it in range(25):
            dists = np.sum((emb[:, None, :] - centers_arr[None, :, :]) ** 2, axis=2)
            new_l = np.argmin(dists, axis=1)
            if np.array_equal(new_l, labels):
                break
            labels = new_l
            for c in range(k):
                pts = emb[labels == c]
                if len(pts) > 0:
                    centers_arr[c] = pts.mean(axis=0)
        inertia = float(np.sum((emb - centers_arr[labels]) ** 2))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels.copy()
    return best_labels

def spectral_modularity_detect(adj: list[list[int]], k: int | None = None, k_max: int = 6, seed: int = 0) -> list[int]:
    """k-free (when k=None) Spectral Modularity clustering: filters positive eigenvalues and selects k maximizing Q."""
    n = len(adj)
    if n == 0:
        return []
    A = np.zeros((n, n), dtype=float)
    for i, nbrs in enumerate(adj):
        for j in nbrs:
            A[i, j] = 1.0
    d = A.sum(axis=1)
    m2 = float(d.sum())
    if m2 <= 0:
        return list(range(n))
    B = A - np.outer(d, d) / m2
    vals, vecs = np.linalg.eigh(B)
    pos_idx = np.where(vals > 1e-8)[0]
    if len(pos_idx) == 0:
        return [0] * n
    rng = np.random.default_rng(seed)
    ks = [k] if k is not None else list(range(2, min(k_max, n - 1, len(pos_idx) + 1) + 1))
    if not ks:
        ks = [2]
    best_labels = [0] * n
    best_q = -1.0
    for kc in ks:
        dim = max(1, min(kc - 1, len(pos_idx)))
        idx = pos_idx[-dim:]
        emb = vecs[:, idx] * np.sqrt(np.maximum(vals[idx], 1e-12))
        lbl = _kmeans_pp(emb, min(kc, n), rng, n_init=4).tolist()
        q = modularity(adj, lbl)
        if q > best_q:
            best_q = q
            best_labels = lbl
    remap = {c: idx for idx, c in enumerate(sorted(set(best_labels)))}
    return [remap[c] for c in best_labels]
