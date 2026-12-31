import math
import numpy as np


def make_dataset(n=90, kind="blobs", seed=0):
    if isinstance(n, bool) or not isinstance(n, int) or n < 6:
        raise ValueError("n must be an integer >= 6")
    rng = np.random.default_rng(seed)
    if kind == "blobs":
        k = 3
        per = n // k
        xs, ys = [], []
        centers = [(-2.2, -1.0), (2.2, -1.0), (0.0, 2.4)]
        for ci, (cx, cy) in enumerate(centers):
            m = per if ci < k - 1 else n - per * (k - 1)
            xs.append(rng.normal([cx, cy], [0.55, 0.55], size=(m, 2)))
            ys.extend([ci] * m)
        return np.vstack(xs), np.array(ys, dtype=np.int64)
    if kind == "rings":
        m1 = n // 2
        m2 = n - m1
        a1 = rng.uniform(0.0, 2.0 * np.pi, m1)
        a2 = rng.uniform(0.0, 2.0 * np.pi, m2)
        r1 = rng.normal(1.2, 0.12, m1)
        r2 = rng.normal(3.2, 0.14, m2)
        X1 = np.column_stack([r1 * np.cos(a1), r1 * np.sin(a1)])
        X2 = np.column_stack([r2 * np.cos(a2), r2 * np.sin(a2)])
        return np.vstack([X1, X2]), np.array([0] * m1 + [1] * m2, dtype=np.int64)
    raise ValueError(f"Unknown kind: {kind}")


def agglomerative_cluster(X, n_clusters=3, linkage="ward"):
    X = np.asarray(X, dtype=np.float64)
    n = len(X)
    if linkage not in ("single", "complete", "average", "ward"):
        raise ValueError(f"Unknown linkage: {linkage}")
    if isinstance(n_clusters, bool) or not isinstance(n_clusters, int) or n_clusters < 1 or n_clusters > n:
        raise ValueError("n_clusters must be integer in [1, n]")
    diff = X[:, None, :] - X[None, :, :]
    D = np.sqrt(np.sum(diff * diff, axis=2))
    np.fill_diagonal(D, math.inf)
    active = list(range(n))
    sizes = {i: 1 for i in range(n)}
    members = {i: [i] for i in range(n)}
    # Lance-Williams dissimilarity matrix update
    while len(active) > n_clusters:
        sub = D[np.ix_(active, active)]
        flat_idx = int(np.argmin(sub))
        ia, ib = divmod(flat_idx, len(active))
        if ia > ib:
            ia, ib = ib, ia
        ca, cb = active[ia], active[ib]
        dab = float(D[ca, cb])
        na, nb = sizes[ca], sizes[cb]
        nab = na + nb
        for ck in active:
            if ck == ca or ck == cb:
                continue
            dak = float(D[ca, ck])
            dbk = float(D[cb, ck])
            nk = sizes[ck]
            if linkage == "single":
                dn = min(dak, dbk)
            elif linkage == "complete":
                dn = max(dak, dbk)
            elif linkage == "average":
                dn = (na * dak + nb * dbk) / nab
            else:  # Ward's method via Lance-Williams formula
                val = ((na + nk) * dak * dak + (nb + nk) * dbk * dbk - nk * dab * dab) / (nab + nk)
                dn = math.sqrt(max(0.0, val))
            D[ca, ck] = D[ck, ca] = dn
        sizes[ca] = nab
        members[ca].extend(members.pop(cb))
        active.pop(ib)
    labels = np.empty(n, dtype=np.int64)
    for cid, c in enumerate(active):
        for idx in members[c]:
            labels[idx] = cid
    return labels


def adjusted_rand_index(y_true, y_pred):
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    n = len(y_true)
    if n < 2:
        return 1.0
    classes = {v: i for i, v in enumerate(np.unique(y_true))}
    clusters = {v: i for i, v in enumerate(np.unique(y_pred))}
    cont = np.zeros((len(classes), len(clusters)), dtype=np.int64)
    for t, p in zip(y_true, y_pred):
        cont[classes[t], clusters[p]] += 1
    comb2 = lambda x: x * (x - 1) // 2
    sum_c = int(np.sum(comb2(cont)))
    sum_a = int(np.sum(comb2(np.sum(cont, axis=1))))
    sum_b = int(np.sum(comb2(np.sum(cont, axis=0))))
    tot = comb2(n)
    expected = (sum_a * sum_b) / tot if tot else 0.0
    max_idx = 0.5 * (sum_a + sum_b)
    denom = max_idx - expected
    return float((sum_c - expected) / denom) if abs(denom) > 1e-12 else 1.0
