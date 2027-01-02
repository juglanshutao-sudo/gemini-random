import numpy as np


def make_blobs(n: int, seed: int, std: float = 1.15) -> tuple[np.ndarray, np.ndarray]:
    """Generate 3 moderately overlapping Gaussian blobs (differentiates Ward vs Single chaining)."""
    rng = np.random.default_rng(seed)
    k = 3
    per = n // k
    centers = np.array([[0.0, 0.0], [3.6, 0.0], [1.8, 3.1]])
    xs, ys = [], []
    for c in range(k):
        m = per if c < k - 1 else n - per * (k - 1)
        xs.append(centers[c] + rng.normal(0.0, std, size=(m, 2)))
        ys.append(np.full(m, c, dtype=int))
    return np.vstack(xs), np.concatenate(ys)


def make_concentric_rings(n: int, seed: int, noise: float = 0.14) -> tuple[np.ndarray, np.ndarray]:
    """Generate 2 well-sampled concentric rings (non-convex manifold)."""
    rng = np.random.default_rng(seed)
    n1 = n // 2
    n2 = n - n1
    t1 = rng.uniform(0, 2 * np.pi, size=n1)
    t2 = rng.uniform(0, 2 * np.pi, size=n2)
    r1 = 1.2 + rng.normal(0.0, noise, size=n1)
    r2 = 3.2 + rng.normal(0.0, noise, size=n2)
    X = np.vstack([np.column_stack([r1 * np.cos(t1), r1 * np.sin(t1)]), np.column_stack([r2 * np.cos(t2), r2 * np.sin(t2)])])
    y = np.concatenate([np.zeros(n1, dtype=int), np.ones(n2, dtype=int)])
    return X, y


def agglomerative_cluster(X: np.ndarray, n_clusters: int, method: str = "ward") -> np.ndarray:
    """Vectorized Lance-Williams agglomerative clustering supporting single, complete, average, and ward."""
    if method not in ("single", "complete", "average", "ward"):
        raise ValueError(f"Unknown linkage method: {method}")
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or X.shape[0] == 0:
        raise ValueError("X must be a non-empty 2D array")
    if not np.all(np.isfinite(X)):
        raise ValueError("X must contain only finite values")
    n = X.shape[0]
    if isinstance(n_clusters, bool) or not isinstance(n_clusters, int) or not (1 <= n_clusters <= n):
        raise ValueError("n_clusters must be an int in [1, n]")
    if n_clusters == n:
        return np.arange(n, dtype=int)

    diff = X[:, None, :] - X[None, :, :]
    D = np.sqrt(np.sum(diff * diff, axis=2))
    np.fill_diagonal(D, np.inf)

    sizes = np.ones(n, dtype=np.float64)
    alive = np.ones(n, dtype=bool)
    members = [[i] for i in range(n)]
    n_alive = n

    while n_alive > n_clusters:
        flat = int(np.argmin(D))
        ca, cb = divmod(flat, n)
        if ca > cb:
            ca, cb = cb, ca
        na, nb = sizes[ca], sizes[cb]
        dab = D[ca, cb]

        # Vectorized Lance-Williams update over all alive clusters other than ca, cb
        mask = alive.copy()
        mask[ca] = False
        mask[cb] = False
        da = D[ca, mask]
        db = D[cb, mask]
        if method == "single":
            dn = np.minimum(da, db)
        elif method == "complete":
            dn = np.maximum(da, db)
        elif method == "average":
            dn = (na * da + nb * db) / (na + nb)
        else:  # ward
            nk = sizes[mask]
            val = ((na + nk) * da * da + (nb + nk) * db * db - nk * dab * dab) / (na + nb + nk)
            dn = np.sqrt(np.maximum(0.0, val))

        D[ca, mask] = dn
        D[mask, ca] = dn
        D[cb, :] = np.inf
        D[:, cb] = np.inf
        alive[cb] = False
        sizes[ca] = na + nb
        members[ca].extend(members[cb])
        members[cb] = []
        n_alive -= 1

    labels = np.empty(n, dtype=int)
    cid = 0
    for i in range(n):
        if alive[i]:
            for idx in members[i]:
                labels[idx] = cid
            cid += 1
    return labels


def adjusted_rand_index(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Compute Hubert-Arabie Adjusted Rand Index (ARI)."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    if y_true.ndim != 1 or y_pred.ndim != 1 or len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must be 1D arrays of equal length")
    n = len(y_true)
    if n < 2:
        return 1.0
    classes, c_inv = np.unique(y_true, return_inverse=True)
    clusters, k_inv = np.unique(y_pred, return_inverse=True)
    cont = np.zeros((len(classes), len(clusters)), dtype=np.int64)
    for ci, ki in zip(c_inv, k_inv):
        cont[ci, ki] += 1
    sum_comb_c = int(np.sum(cont * (cont - 1) // 2))
    a = np.sum(cont, axis=1)
    b = np.sum(cont, axis=0)
    sum_a = int(np.sum(a * (a - 1) // 2))
    sum_b = int(np.sum(b * (b - 1) // 2))
    tot = n * (n - 1) // 2
    expected = (sum_a * sum_b) / tot if tot else 0.0
    max_idx = 0.5 * (sum_a + sum_b)
    denom = max_idx - expected
    if abs(denom) < 1e-12:
        return 1.0 if sum_comb_c == expected else 0.0
    return float((sum_comb_c - expected) / denom)
