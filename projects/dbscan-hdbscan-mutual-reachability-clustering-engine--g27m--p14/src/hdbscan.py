import math

def _validate_points(points):
    if not points:
        return []
    dim = len(points[0])
    out = []
    for p in points:
        if len(p) != dim:
            raise ValueError("All points must have equal dimensionality")
        row = tuple(float(v) for v in p)
        if not all(math.isfinite(v) for v in row):
            raise ValueError("All point coordinates must be finite")
        out.append(row)
    return out

def _euclid(a, b):
    return math.hypot(*(x - y for x, y in zip(a, b)))

def dbscan(points, eps=0.5, min_samples=4):
    if not math.isfinite(eps) or eps < 0:
        raise ValueError("eps must be finite and >= 0")
    if min_samples < 1:
        raise ValueError("min_samples must be >= 1")
    pts = _validate_points(points)
    n = len(pts)
    labels = [-2] * n
    cid = 0
    for i in range(n):
        if labels[i] != -2:
            continue
        nbrs = [j for j in range(n) if _euclid(pts[i], pts[j]) <= eps]
        if len(nbrs) < min_samples:
            labels[i] = -1
            continue
        labels[i] = cid
        queue = list(nbrs)
        in_queue = set(nbrs)
        idx = 0
        while idx < len(queue):
            q = queue[idx]; idx += 1
            if labels[q] == -1:
                labels[q] = cid
            if labels[q] != -2:
                continue
            labels[q] = cid
            qnbrs = [j for j in range(n) if _euclid(pts[q], pts[j]) <= eps]
            if len(qnbrs) >= min_samples:
                for nb in qnbrs:
                    if nb not in in_queue:
                        in_queue.add(nb); queue.append(nb)
        cid += 1
    return labels

def hdbscan(points, min_cluster_size=4, min_samples=None):
    pts = _validate_points(points)
    n = len(pts)
    if min_cluster_size < 2:
        raise ValueError("min_cluster_size must be >= 2")
    if min_samples is None:
        min_samples = min_cluster_size
    if min_samples < 1:
        raise ValueError("min_samples must be >= 1")
    if n < min_cluster_size:
        return [-1] * n, [0.0] * n
    D = [[_euclid(pts[i], pts[j]) for j in range(n)] for i in range(n)]
    core = [sorted(D[i])[min(min_samples, n) - 1] for i in range(n)]
    in_tree = [False] * n
    min_edge = [float("inf")] * n
    parent = [-1] * n
    min_edge[0] = 0.0
    mst_edges = []
    for _ in range(n):
        u = -1; best = float("inf")
        for i in range(n):
            if not in_tree[i] and min_edge[i] < best:
                best = min_edge[i]; u = i
        in_tree[u] = True
        if parent[u] != -1:
            mst_edges.append((best, parent[u], u))
        for v in range(n):
            if not in_tree[v]:
                mrd = max(core[u], core[v], D[u][v])
                if mrd < min_edge[v]:
                    min_edge[v] = mrd; parent[v] = u
    mst_edges.sort(key=lambda e: e[0])
    uf_parent = list(range(2 * n))
    members = [{i} for i in range(n)] + [set() for _ in range(n)]
    next_id = n
    def find(x):
        while uf_parent[x] != x:
            uf_parent[x] = uf_parent[uf_parent[x]]; x = uf_parent[x]
        return x
    dendro = []
    for w, u, v in mst_edges:
        ru, rv = find(u), find(v)
        if ru == rv: continue
        nid = next_id; next_id += 1
        uf_parent[ru] = nid; uf_parent[rv] = nid
        members[nid] = members[ru] | members[rv]
        dendro.append((nid, ru, rv, w))
    if not dendro:
        return [-1] * n, core
    root = dendro[-1][0]
    children_map = {nid: (ru, rv, w) for nid, ru, rv, w in dendro}
    cond_children = {root: []}
    cond_stability = {root: 0.0}
    cond_points = {root: set(members[root])}

    def condense(node, cur_cluster, lam_parent):
        if node < n: return
        left, right, w = children_map[node]
        lam = 1.0 / max(w, 1e-12)
        sl, sr = len(members[left]), len(members[right])
        if sl >= min_cluster_size and sr >= min_cluster_size:
            cond_children[cur_cluster].extend([left, right])
            for ch in (left, right):
                cond_children[ch] = []; cond_stability[ch] = 0.0; cond_points[ch] = set(members[ch])
                condense(ch, ch, lam)
        elif sl >= min_cluster_size:
            cond_stability[cur_cluster] += sr * max(0.0, lam - lam_parent)
            condense(left, cur_cluster, lam_parent)
        elif sr >= min_cluster_size:
            cond_stability[cur_cluster] += sl * max(0.0, lam - lam_parent)
            condense(right, cur_cluster, lam_parent)
        else:
            cond_stability[cur_cluster] += (sl + sr) * max(0.0, lam - lam_parent)

    condense(root, root, 0.0)
    selected = set()
    def select_eom(c):
        ch = cond_children[c]
        if not ch:
            selected.add(c); return cond_stability[c]
        child_sum = sum(select_eom(x) for x in ch)
        if c != root and cond_stability[c] > child_sum:
            def clear_desc(x):
                selected.discard(x)
                for y in cond_children[x]: clear_desc(y)
            for x in ch: clear_desc(x)
            selected.add(c); return cond_stability[c]
        return child_sum
    select_eom(root)
    labels = [-1] * n
    for cid, cnode in enumerate(sorted(selected)):
        for pt in cond_points[cnode]:
            labels[pt] = cid
    return labels, core
