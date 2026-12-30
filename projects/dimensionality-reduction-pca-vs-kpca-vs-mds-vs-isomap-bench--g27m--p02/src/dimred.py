import heapq
import numpy as np

def pairwise_sq_dists(X):
    sq = np.sum(X * X, axis=1, keepdims=True)
    D2 = sq + sq.T - 2.0 * (X @ X.T)
    return np.maximum(D2, 0.0)

def fit_pca(X, n_components=2):
    Xc = X - np.mean(X, axis=0, keepdims=True)
    U, S, _ = np.linalg.svd(Xc, full_matrices=False)
    return U[:, :n_components] * S[:n_components]

def fit_kernel_pca_rbf(X, n_components=2, gamma=None):
    D2 = pairwise_sq_dists(X)
    if gamma is None:
        med = np.median(D2[D2 > 0]) if np.any(D2 > 0) else 1.0
        gamma = 1.0 / max(med, 1e-12)
    K = np.exp(-gamma * D2)
    n = K.shape[0]
    row_mean = np.mean(K, axis=1, keepdims=True)
    col_mean = np.mean(K, axis=0, keepdims=True)
    tot_mean = np.mean(K)
    Kc = K - row_mean - col_mean + tot_mean
    evals, evecs = np.linalg.eigh(Kc)
    idx = np.argsort(evals)[::-1][:n_components]
    vals = np.maximum(evals[idx], 0.0)
    return evecs[:, idx] * np.sqrt(vals)

def fit_classical_mds(X, n_components=2, D_in=None):
    D2 = pairwise_sq_dists(X) if D_in is None else (D_in ** 2)
    row_mean = np.mean(D2, axis=1, keepdims=True)
    col_mean = np.mean(D2, axis=0, keepdims=True)
    tot_mean = np.mean(D2)
    B = -0.5 * (D2 - row_mean - col_mean + tot_mean)
    evals, evecs = np.linalg.eigh(B)
    idx = np.argsort(evals)[::-1][:n_components]
    vals = np.maximum(evals[idx], 0.0)
    return evecs[:, idx] * np.sqrt(vals)

def fit_isomap(X, n_components=2, k_neighbors=10):
    n = X.shape[0]
    D = np.sqrt(pairwise_sq_dists(X))
    adj = [[] for _ in range(n)]
    for i in range(n):
        nbrs = np.argsort(D[i])[1:k_neighbors + 1]
        for j in nbrs:
            w = float(D[i, j])
            adj[i].append((int(j), w))
            adj[int(j)].append((i, w))
    # All-pairs Dijkstra for geodesic distances
    G = np.full((n, n), np.inf, dtype=float)
    for s in range(n):
        G[s, s] = 0.0
        pq = [(0.0, s)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > G[s, u]:
                continue
            for v, w in adj[u]:
                nd = d + w
                if nd < G[s, v]:
                    G[s, v] = nd
                    heapq.heappush(pq, (nd, v))
    # Handle any disconnected components gracefully
    finite_max = np.max(G[np.isfinite(G)]) if np.any(np.isfinite(G)) else 1.0
    G = np.where(np.isfinite(G), G, finite_max * 2.0)
    return fit_classical_mds(X, n_components=n_components, D_in=G)

def trustworthiness(X, Z, k=10):
    n = X.shape[0]
    if n <= k + 1:
        return 1.0
    Dx = pairwise_sq_dists(X)
    Dz = pairwise_sq_dists(Z)
    orig_ranks = np.argsort(np.argsort(Dx, axis=1), axis=1)
    emb_nbrs = np.argsort(Dz, axis=1)[:, 1:k + 1]
    penalty = 0.0
    for i in range(n):
        for j in emb_nbrs[i]:
            r = int(orig_ranks[i, j])
            if r > k:
                penalty += (r - k)
    denom = n * k * (2 * n - 3 * k - 1)
    return float(1.0 - (2.0 / denom) * penalty) if denom > 0 else 1.0

def make_swiss_roll(n=240, noise=0.05, seed=42):
    rng = np.random.default_rng(seed)
    t = 1.5 * np.pi * (1.0 + 2.0 * rng.random(n))
    h = 25.0 * rng.random(n)
    X = np.column_stack([t * np.cos(t), h, t * np.sin(t)])
    X += rng.normal(0.0, noise, size=X.shape)
    return X, t

def make_s_curve(n=240, noise=0.05, seed=42):
    rng = np.random.default_rng(seed)
    t = 3.0 * np.pi * (rng.random(n) - 0.5)
    h = 2.0 * rng.random(n)
    X = np.column_stack([np.sin(t), h, np.sign(t) * (np.cos(t) - 1.0)])
    X += rng.normal(0.0, noise, size=X.shape)
    return X, t

def make_concentric_spheres(n=240, seed=42):
    rng = np.random.default_rng(seed)
    half = n // 2
    u1 = rng.normal(size=(half, 3))
    u1 /= np.linalg.norm(u1, axis=1, keepdims=True)
    u2 = rng.normal(size=(n - half, 3))
    u2 /= np.linalg.norm(u2, axis=1, keepdims=True)
    X = np.vstack([u1 * 1.0, u2 * 3.0])
    y = np.concatenate([np.zeros(half), np.ones(n - half)])
    return X, y
