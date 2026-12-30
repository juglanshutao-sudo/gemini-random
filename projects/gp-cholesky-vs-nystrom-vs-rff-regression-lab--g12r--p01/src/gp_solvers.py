"""Gaussian Process Regression Scaling Lab: Exact Cholesky vs Nystrom vs RFF vs Local kNN-GP."""
import numpy as np
from scipy.linalg import cho_factor, cho_solve, solve_triangular


def rbf_kernel(X1, X2, lengthscale=1.0, variance=1.0):
    if lengthscale <= 0 or variance <= 0:
        raise ValueError("lengthscale and variance must be positive")
    X1 = np.atleast_2d(np.asarray(X1, dtype=np.float64))
    X2 = np.atleast_2d(np.asarray(X2, dtype=np.float64))
    d2 = np.sum((X1[:, None, :] - X2[None, :, :]) ** 2, axis=-1)
    return variance * np.exp(-0.5 * d2 / (lengthscale ** 2))


def matern32_kernel(X1, X2, lengthscale=1.0, variance=1.0):
    if lengthscale <= 0 or variance <= 0:
        raise ValueError("lengthscale and variance must be positive")
    X1 = np.atleast_2d(np.asarray(X1, dtype=np.float64))
    X2 = np.atleast_2d(np.asarray(X2, dtype=np.float64))
    r = np.sqrt(np.maximum(np.sum((X1[:, None, :] - X2[None, :, :]) ** 2, axis=-1), 0.0))
    s = np.sqrt(3.0) * r / lengthscale
    return variance * (1.0 + s) * np.exp(-s)


def exact_gp_predict(X_tr, y_tr, X_te, lengthscale=1.0, variance=1.0, noise_var=0.04, kernel="rbf"):
    if noise_var <= 0:
        raise ValueError("noise_var must be positive")
    kfn = rbf_kernel if kernel == "rbf" else matern32_kernel
    K = kfn(X_tr, X_tr, lengthscale, variance)
    K[np.diag_indices_from(K)] += noise_var + 1e-8
    c, low = cho_factor(K, lower=True)
    alpha = cho_solve((c, low), y_tr)
    K_s = kfn(X_tr, X_te, lengthscale, variance)
    mean = K_s.T @ alpha
    v = solve_triangular(c, K_s, lower=True)
    var = np.maximum(variance - np.sum(v ** 2, axis=0) + noise_var, 1e-9)
    return mean, var


def nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=64, lengthscale=1.0, variance=1.0, noise_var=0.04, kernel="rbf", seed=0):
    """Nystrom / Subset-of-Regressors (SoR/FITC-like) GP with O(N M^2) complexity."""
    if noise_var <= 0:
        raise ValueError("noise_var must be positive")
    n = len(X_tr)
    m = min(int(n_inducing), n)
    if m < 1:
        raise ValueError("n_inducing must be >= 1")
    rng = np.random.default_rng(seed)
    idx = rng.choice(n, size=m, replace=False)
    Z = X_tr[idx]
    kfn = rbf_kernel if kernel == "rbf" else matern32_kernel
    K_mm = kfn(Z, Z, lengthscale, variance)
    K_mm[np.diag_indices_from(K_mm)] += 1e-6 * variance
    K_nm = kfn(X_tr, Z, lengthscale, variance)
    K_sm = kfn(X_te, Z, lengthscale, variance)

    # Woodbury identity: (K_nm K_mm^-1 K_mn + sigma^2 I)^-1 y
    B = K_mm + (K_nm.T @ K_nm) / noise_var
    B[np.diag_indices_from(B)] += 1e-7 * variance
    cB, lowB = cho_factor(B, lower=True)
    w = cho_solve((cB, lowB), (K_nm.T @ y_tr) / noise_var)
    mean = K_sm @ w

    # Predictive variance: k(x,x) - k_sm K_mm^-1 k_ms + k_sm B^-1 k_ms + noise_var
    cM, lowM = cho_factor(K_mm, lower=True)
    vM = solve_triangular(cM, K_sm.T, lower=True)
    vB = solve_triangular(cB, K_sm.T, lower=True)
    var = np.maximum(variance - np.sum(vM ** 2, axis=0) + np.sum(vB ** 2, axis=0) + noise_var, 1e-9)
    return mean, var


def rff_gp_predict(X_tr, y_tr, X_te, n_features=128, lengthscale=1.0, variance=1.0, noise_var=0.04, seed=0):
    """Random Fourier Features (Rahimi & Recht 2007) RBF GP approximation in O(N D^2)."""
    if noise_var <= 0 or n_features < 1:
        raise ValueError("noise_var must be > 0 and n_features >= 1")
    rng = np.random.default_rng(seed)
    d = X_tr.shape[1]
    W = rng.normal(0.0, 1.0 / lengthscale, size=(d, n_features))
    b = rng.uniform(0.0, 2.0 * np.pi, size=(1, n_features))
    scale = np.sqrt(2.0 * variance / n_features)
    Phi_tr = scale * np.cos(X_tr @ W + b)
    Phi_te = scale * np.cos(X_te @ W + b)

    A = Phi_tr.T @ Phi_tr + noise_var * np.eye(n_features)
    cA, lowA = cho_factor(A, lower=True)
    w = cho_solve((cA, lowA), Phi_tr.T @ y_tr)
    mean = Phi_te @ w
    vA = solve_triangular(cA, Phi_te.T, lower=True)
    var = np.maximum(noise_var * (1.0 + np.sum(vA ** 2, axis=0)), 1e-9)
    return mean, var


def local_knn_gp_predict(X_tr, y_tr, X_te, k=40, lengthscale=1.0, variance=1.0, noise_var=0.04, kernel="rbf"):
    """Local k-Nearest-Neighbor GP fitting exact GP on each test point's k nearest training points."""
    if k < 2 or noise_var <= 0:
        raise ValueError("k must be >= 2 and noise_var > 0")
    k_eff = min(k, len(X_tr))
    kfn = rbf_kernel if kernel == "rbf" else matern32_kernel
    d2 = np.sum((X_te[:, None, :] - X_tr[None, :, :]) ** 2, axis=-1)
    nn_idx = np.argpartition(d2, kth=k_eff - 1, axis=1)[:, :k_eff]
    means = np.empty(len(X_te), dtype=np.float64)
    vars_ = np.empty(len(X_te), dtype=np.float64)
    for i in range(len(X_te)):
        idx = nn_idx[i]
        m_i, v_i = exact_gp_predict(X_tr[idx], y_tr[idx], X_te[i : i + 1], lengthscale, variance, noise_var, kernel)
        means[i] = m_i[0]
        vars_[i] = v_i[0]
    return means, vars_


def gaussian_nll(y_true, mean, var):
    return float(0.5 * np.mean(np.log(2.0 * np.pi * var) + ((y_true - mean) ** 2) / var))


def make_gp_dataset(regime, n_train, n_test=200, seed=0):
    rng = np.random.default_rng(seed)
    if regime == "smooth_1d":
        X_tr = rng.uniform(-4.0, 4.0, size=(n_train, 1))
        X_te = np.linspace(-4.0, 4.0, n_test)[:, None]
        f = lambda x: np.sin(1.8 * x[:, 0]) + 0.4 * np.cos(3.7 * x[:, 0])
        noise = 0.2
    elif regime == "friedman_5d":
        X_tr = rng.uniform(0.0, 1.0, size=(n_train, 5))
        X_te = rng.uniform(0.0, 1.0, size=(n_test, 5))
        f = lambda x: (
            np.sin(np.pi * x[:, 0] * x[:, 1])
            + 2.0 * (x[:, 2] - 0.5) ** 2
            + 1.0 * x[:, 3]
            + 0.5 * x[:, 4]
        )
        noise = 0.2
    else:
        raise ValueError(f"Unknown regime: {regime}")
    y_tr = f(X_tr) + rng.normal(0.0, noise, size=n_train)
    y_te = f(X_te)
    return X_tr, y_tr, X_te, y_te, noise ** 2
