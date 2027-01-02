import numpy as np

def mean_impute(X):
    X_out = np.asarray(X, dtype=float).copy()
    col_means = np.nanmean(X_out, axis=0)
    col_means = np.where(np.isnan(col_means), 0.0, col_means)
    inds = np.where(np.isnan(X_out))
    X_out[inds] = np.take(col_means, inds[1])
    return X_out

def knn_impute(X, k=5):
    X = np.asarray(X, dtype=float)
    mask = np.isnan(X)
    X_out = mean_impute(X)
    n, d = X.shape
    obs = (~mask).astype(float)
    mu = np.nanmean(X, axis=0)
    mu = np.where(np.isnan(mu), 0.0, mu)
    sd = np.nanstd(X, axis=0)
    sd = np.where((sd < 1e-12) | np.isnan(sd), 1.0, sd)
    Z = np.where(mask, 0.0, (X - mu) / sd)
    # Vectorized pairwise masked Euclidean distance matrix (BLAS matmul)
    Z2 = Z * Z
    common = obs @ obs.T
    sq_dist = (Z2 @ obs.T) + (obs @ Z2.T) - 2.0 * (Z @ Z.T)
    sq_dist = np.maximum(sq_dist, 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        dists = np.where(common > 0, np.sqrt(sq_dist / np.maximum(common, 1.0)), np.inf)
    np.fill_diagonal(dists, np.inf)
    for i in range(n):
        miss_cols = np.where(mask[i])[0]
        if len(miss_cols) == 0:
            continue
        for col in miss_cols:
            valid = np.where(~mask[:, col])[0]
            if len(valid) == 0:
                continue
            d_valid = dists[i, valid]
            finite_mask = np.isfinite(d_valid)
            if not np.any(finite_mask):
                continue  # fallback to mean_impute already in X_out[i, col]
            valid = valid[finite_mask]
            d_valid = d_valid[finite_mask]
            kk = min(k, len(valid))
            order = np.argpartition(d_valid, kk - 1)[:kk]
            nbrs = valid[order]
            w = 1.0 / (d_valid[order] + 1e-6)
            X_out[i, col] = float(np.sum(w * X[nbrs, col]) / np.sum(w))
    return X_out

def mice_ridge_impute(X, max_iter=10, alpha=1.0, tol=1e-4):
    X = np.asarray(X, dtype=float)
    mask = np.isnan(X)
    X_out = mean_impute(X)
    n, d = X.shape
    for _ in range(max_iter):
        prev = X_out[mask].copy()
        for col in range(d):
            miss = mask[:, col]
            obs = ~miss
            if not np.any(miss) or np.sum(obs) < 2:
                continue
            other = [c for c in range(d) if c != col]
            Xo = X_out[np.ix_(obs, other)]
            yo = X_out[obs, col]
            Xm = X_out[np.ix_(miss, other)]
            Xo_aug = np.column_stack([Xo, np.ones(len(Xo))])
            Xm_aug = np.column_stack([Xm, np.ones(len(Xm))])
            reg = np.eye(Xo_aug.shape[1]) * max(alpha, 1e-8)
            reg[-1, -1] = 1e-10
            w = np.linalg.solve(Xo_aug.T @ Xo_aug + reg, Xo_aug.T @ yo)
            X_out[miss, col] = Xm_aug @ w
        if len(prev) > 0 and np.max(np.abs(X_out[mask] - prev)) < tol:
            break
    return X_out

def soft_svd_impute(X, max_iter=35, lam=1.5, tol=1e-4):
    # Pure convex nuclear-norm SoftImpute (no oracle rank truncation!)
    X = np.asarray(X, dtype=float)
    mask = np.isnan(X)
    X_out = mean_impute(X)
    for _ in range(max_iter):
        prev = X_out[mask].copy()
        mu = np.mean(X_out, axis=0)
        Xc = X_out - mu
        U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
        s_shrunk = np.maximum(s - lam, 0.0)
        X_rec = (U * s_shrunk) @ Vt + mu
        X_out[mask] = X_rec[mask]
        if len(prev) > 0 and np.max(np.abs(X_out[mask] - prev)) < tol:
            break
    return X_out
