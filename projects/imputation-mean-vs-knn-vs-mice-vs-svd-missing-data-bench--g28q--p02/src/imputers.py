import numpy as np

def mean_impute(X):
    X_out = X.copy()
    col_means = np.nanmean(X_out, axis=0)
    col_means = np.where(np.isnan(col_means), 0.0, col_means)
    inds = np.where(np.isnan(X_out))
    X_out[inds] = np.take(col_means, inds[1])
    return X_out

def knn_impute(X, k=5):
    X_init = mean_impute(X)
    mask = np.isnan(X)
    n, d = X.shape
    X_out = X_init.copy()
    std = np.std(X_init, axis=0)
    std[std < 1e-12] = 1.0
    Z = (X_init - np.mean(X_init, axis=0)) / std
    for i in range(n):
        if not np.any(mask[i]):
            continue
        obs_i = ~mask[i]
        dists = np.full(n, np.inf)
        for j in range(n):
            if i == j:
                continue
            common = obs_i & (~mask[j])
            if np.any(common):
                diff = Z[i, common] - Z[j, common]
                dists[j] = np.sqrt(np.mean(diff * diff))
        for col in np.where(mask[i])[0]:
            valid = np.where(~mask[:, col])[0]
            if len(valid) == 0:
                continue
            d_valid = dists[valid]
            order = np.argsort(d_valid)[:k]
            nbrs = valid[order]
            w = 1.0 / (d_valid[order] + 1e-6)
            X_out[i, col] = float(np.sum(w * X[nbrs, col]) / np.sum(w))
    return X_out

def mice_ridge_impute(X, max_iter=8, alpha=1.0):
    mask = np.isnan(X)
    X_out = mean_impute(X)
    n, d = X.shape
    for _ in range(max_iter):
        for col in range(d):
            miss = mask[:, col]
            if not np.any(miss):
                continue
            obs = ~miss
            other = [c for c in range(d) if c != col]
            Xo = X_out[np.ix_(obs, other)]
            yo = X_out[obs, col]
            Xm = X_out[np.ix_(miss, other)]
            Xo_aug = np.column_stack([Xo, np.ones(len(Xo))])
            Xm_aug = np.column_stack([Xm, np.ones(len(Xm))])
            reg = np.eye(Xo_aug.shape[1]) * alpha
            reg[-1, -1] = 0.0
            w = np.linalg.solve(Xo_aug.T @ Xo_aug + reg, Xo_aug.T @ yo)
            X_out[miss, col] = Xm_aug @ w
    return X_out

def soft_svd_impute(X, rank=3, max_iter=25, lam=0.5):
    mask = np.isnan(X)
    X_out = mean_impute(X)
    for _ in range(max_iter):
        mu = np.mean(X_out, axis=0)
        Xc = X_out - mu
        U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
        s_shrunk = np.maximum(s - lam, 0.0)
        s_shrunk[rank:] = 0.0
        X_rec = (U * s_shrunk) @ Vt + mu
        X_out[mask] = X_rec[mask]
    return X_out
