import math

def _euclid(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

def dbscan(points, eps=0.5, min_samples=4):
    n = len(points)
    labels = [-2] * n  # -2 unvisited, -1 noise
    cid = 0
    for i in range(n):
        if labels[i] != -2:
            continue
        nbrs = [j for j in range(n) if _euclid(points[i], points[j]) <= eps]
        if len(nbrs) < min_samples:
            labels[i] = -1
            continue
        labels[i] = cid
        queue = list(nbrs)
        idx = 0
        while idx < len(queue):
            q = queue[idx]; idx += 1
            if labels[q] == -1:
                labels[q] = cid
            if labels[q] != -2:
                continue
            labels[q] = cid
            qnbrs = [j for j in range(n) if _euclid(points[q], points[j]) <= eps]
            if len(qnbrs) >= min_samples:
                queue.extend(qnbrs)
        cid += 1
    return labels

def hdbscan(points, min_cluster_size=4, min_samples=None):
    n = len(points)
    if n == 0:
        return [], []
    if min_samples is None:
        min_samples = min_cluster_size
    if min_cluster_size < 2:
        raise ValueError("min_cluster_size must be >= 2")
    # 1. Pairwise distances & core distances
    D = [[_euclid(points[i], points[j]) for j in range(n)] for i in range(n)]
    core = []
    for i in range(n):
        sd = sorted(D[i])
        k = min(min_samples, n) - 1
        core.append(sd[k])
    # 2. Prim's MST on mutual reachability distance
    in_tree = [False] * n
    min_edge = [float("inf")] * n
    parent = [-1] * n
    min_edge[0] = 0.0
    mst_edges = []
    for _ in range(n):
        u = -1
        best = float("inf")
        for i in range(n):
            if not in_tree[i] and min_edge[i] < best:
                best = min_edge[i]
                u = i
        in_tree[u] = True
        if parent[u] != -1:
            mst_edges.append((best, parent[u], u))
        for v in range(n):
            if not in_tree[v]:
                mrd = max(core[u], core[v], D[u][v])
                if mrd < min_edge[v]:
                    min_edge[v] = mrd
                    parent[v] = u
    mst_edges.sort(key=lambda e: e[0])
    # 3. Single-linkage hierarchy & Excess-of-Mass (EOM) condensed tree extraction
    uf_parent = list(range(2 * n))
    comp_size = [1] * n + [0] * n
    members = [{i} for i in range(n)] + [set() for _ in range(n)]
    next_id = n

    def find(x):
        while uf_parent[x] != x:
            uf_parent[x] = uf_parent[uf_parent[x]]
            x = uf_parent[x]
        return x

    # Build condensed tree nodes: node_id -> {"parent", "children", "lam_birth", "stability", "points"}
    # Traverse MST in increasing weight -> build dendrogram first
    dendro = []
    for w, u, v in mst_edges:
        ru, rv = find(u), find(v)
        if ru == rv:
            continue
        nid = next_id; next_id += 1
        uf_parent[ru] = nid
        uf_parent[rv] = nid
        comp_size[nid] = comp_size[ru] + comp_size[rv]
        members[nid] = members[ru] | members[rv]
        dendro.append((nid, ru, rv, w))

    # Top-down condensation from root
    if not dendro:
        return [-1] * n, core
    root = dendro[-1][0]
    children_map = {nid: (ru, rv, w) for nid, ru, rv, w in dendro}
    # Assign condensed cluster IDs
    cond_children = {root: []}
    cond_stability = {root: 0.0}
    cond_points = {root: set(members[root])}

    def condense(node, cur_cluster, lam_parent):
        if node < n:
            return
        left, right, w = children_map[node]
        lam = 1.0 / max(w, 1e-12)
        sl, sr = len(members[left]), len(members[right])
        if sl >= min_cluster_size and sr >= min_cluster_size:
            # Real split into two condensed clusters
            cond_children[cur_cluster].extend([left, right])
            for ch in (left, right):
                cond_children[ch] = []
                cond_stability[ch] = 0.0
                cond_points[ch] = set(members[ch])
                condense(ch, ch, lam)
        elif sl >= min_cluster_size:
            # right falls out as noise at lambda
            cond_stability[cur_cluster] += sr * max(0.0, lam - lam_parent)
            condense(left, cur_cluster, lam_parent)
        elif sr >= min_cluster_size:
            cond_stability[cur_cluster] += sl * max(0.0, lam - lam_parent)
            condense(right, cur_cluster, lam_parent)
        else:
            cond_stability[cur_cluster] += (sl + sr) * max(0.0, lam - lam_parent)

    condense(root, root, 0.0)
    # Bottom-up EOM selection (skip selecting root alone if it has children)
    selected = set()
    def select_eom(c):
        ch = cond_children[c]
        if not ch:
            selected.add(c)
            return cond_stability[c]
        child_sum = sum(select_eom(x) for x in ch)
        if c != root and cond_stability[c] > child_sum:
            # Deselect descendants, select c
            def clear_desc(x):
                selected.discard(x)
                for y in cond_children[x]:
                    clear_desc(y)
            for x in ch:
                clear_desc(x)
            selected.add(c)
            return cond_stability[c]
        return child_sum

    select_eom(root)
    labels = [-1] * n
    for cid, cnode in enumerate(sorted(selected)):
        for pt in cond_points[cnode]:
            labels[pt] = cid
    return labels, core
