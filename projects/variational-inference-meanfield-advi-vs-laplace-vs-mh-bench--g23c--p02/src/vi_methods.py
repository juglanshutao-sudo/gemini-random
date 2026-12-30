"""Posterior Inference V2: Mean-Field ADVI, Full-Rank ADVI, Laplace, Importance Sampling (ESS), Metropolis-Hastings (ESS)."""
import math
import numpy as np

def make_gaussian_target(dim: int, rho: float):
    cov = np.full((dim, dim), rho, dtype=float)
    np.fill_diagonal(cov, 1.0)
    prec = np.linalg.inv(cov)
    mu = np.linspace(0.5, -0.5, dim)
    def log_p(z):
        d = z - mu
        return -0.5 * float(d @ prec @ d)
    def grad_log_p(z):
        return -(prec @ (z - mu))
    def hess_log_p(z):
        return -prec
    return log_p, grad_log_p, hess_log_p, mu, cov

def make_banana_target(b: float = 0.5):
    """Non-Gaussian 2D Rosenbrock/Banana posterior: x0 ~ N(0, 2^2), x1 | x0 ~ N(b*(x0^2 - 4), 1).
    Exact moments: E[x0]=0, E[x1]=0, Var[x0]=4, Var[x1]=1 + 32*b^2. Mode is at (0, -4*b)!
    """
    true_mu = np.array([0.0, 0.0])
    true_std = np.array([2.0, math.sqrt(1.0 + 32.0 * b * b)])
    def log_p(z):
        x0, x1 = float(z[0]), float(z[1])
        r = x1 - b * (x0 * x0 - 4.0)
        return -0.5 * (x0 * x0 / 4.0 + r * r)
    def grad_log_p(z):
        x0, x1 = float(z[0]), float(z[1])
        r = x1 - b * (x0 * x0 - 4.0)
        return np.array([-x0 / 4.0 + 2.0 * b * x0 * r, -r])
    def hess_log_p(z):
        x0, x1 = float(z[0]), float(z[1])
        r = x1 - b * (x0 * x0 - 4.0)
        h00 = -0.25 + 2.0 * b * r - 4.0 * (b * b) * (x0 * x0)
        h01 = 2.0 * b * x0
        h11 = -1.0
        return np.array([[h00, h01], [h01, h11]])
    return log_p, grad_log_p, hess_log_p, true_mu, true_std

def _compute_ess_1d(x: np.ndarray) -> float:
    n = len(x)
    if n < 10:
        return float(n)
    xc = x - np.mean(x)
    v = float(np.dot(xc, xc) / n)
    if v <= 1e-15:
        return 1.0
    max_lag = min(n // 3, 100)
    tau = 1.0
    for lag in range(1, max_lag):
        ac = float(np.dot(xc[:-lag], xc[lag:]) / ((n - lag) * v))
        if ac <= 0.0:
            break
        tau += 2.0 * ac
    return max(1.0, float(n) / tau)

def run_meanfield_advi(grad_log_p, dim: int, steps: int = 450, n_mc: int = 16, lr: float = 0.05, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    mu = np.zeros(dim)
    log_s = np.zeros(dim)
    m_mu, v_mu = np.zeros(dim), np.zeros(dim)
    m_ls, v_ls = np.zeros(dim), np.zeros(dim)
    for t in range(1, steps + 1):
        lr_t = lr / (1.0 + 0.004 * t)
        s = np.exp(np.clip(log_s, -5.0, 3.0))
        eps = rng.standard_normal((n_mc, dim))
        zs = mu[None, :] + eps * s[None, :]
        grads = np.array([grad_log_p(z) for z in zs])
        g_mu = grads.mean(axis=0)
        g_ls = (grads * eps * s[None, :]).mean(axis=0) + 1.0
        b1, b2, e = 0.9, 0.999, 1e-8
        m_mu = b1 * m_mu + (1 - b1) * g_mu
        v_mu = b2 * v_mu + (1 - b2) * (g_mu ** 2)
        m_ls = b1 * m_ls + (1 - b1) * g_ls
        v_ls = b2 * v_ls + (1 - b2) * (g_ls ** 2)
        mu += lr_t * (m_mu / (1 - b1 ** t)) / (np.sqrt(v_mu / (1 - b2 ** t)) + e)
        log_s = np.clip(log_s + lr_t * (m_ls / (1 - b1 ** t)) / (np.sqrt(v_ls / (1 - b2 ** t)) + e), -5.0, 3.0)
    std = np.exp(log_s)
    return {"mean": mu, "std": std}

def run_fullrank_advi(grad_log_p, dim: int, steps: int = 500, n_mc: int = 16, lr: float = 0.04, seed: int = 0) -> dict:
    """Full-Rank ADVI via lower-triangular Cholesky factor L with exp(diag)."""
    rng = np.random.default_rng(seed)
    mu = np.zeros(dim)
    L_raw = np.zeros((dim, dim))
    tril_idx = np.tril_indices(dim)
    diag_idx = np.arange(dim)
    m_mu, v_mu = np.zeros(dim), np.zeros(dim)
    m_L, v_L = np.zeros((dim, dim)), np.zeros((dim, dim))
    for t in range(1, steps + 1):
        lr_t = lr / (1.0 + 0.004 * t)
        L = np.tril(L_raw)
        L[diag_idx, diag_idx] = np.exp(np.clip(L_raw[diag_idx, diag_idx], -4.0, 2.5))
        eps = rng.standard_normal((n_mc, dim))
        zs = mu[None, :] + eps @ L.T
        grads = np.array([grad_log_p(z) for z in zs])
        g_mu = grads.mean(axis=0)
        g_L = np.tril((grads.T @ eps) / n_mc)
        # Chain rule for exp on diagonal + entropy gradient (+1 on log_diag)
        g_L_raw = g_L.copy()
        g_L_raw[diag_idx, diag_idx] = g_L[diag_idx, diag_idx] * L[diag_idx, diag_idx] + 1.0
        b1, b2, e = 0.9, 0.999, 1e-8
        m_mu = b1 * m_mu + (1 - b1) * g_mu
        v_mu = b2 * v_mu + (1 - b2) * (g_mu ** 2)
        m_L = b1 * m_L + (1 - b1) * g_L_raw
        v_L = b2 * v_L + (1 - b2) * (g_L_raw ** 2)
        mu += lr_t * (m_mu / (1 - b1 ** t)) / (np.sqrt(v_mu / (1 - b2 ** t)) + e)
        L_raw += lr_t * (m_L / (1 - b1 ** t)) / (np.sqrt(v_L / (1 - b2 ** t)) + e)
        L_raw = np.tril(L_raw)
        L_raw[diag_idx, diag_idx] = np.clip(L_raw[diag_idx, diag_idx], -4.0, 2.5)
    L = np.tril(L_raw)
    L[diag_idx, diag_idx] = np.exp(L_raw[diag_idx, diag_idx])
    cov = L @ L.T
    return {"mean": mu, "std": np.sqrt(np.maximum(np.diag(cov), 1e-12))}

def run_laplace(log_p, grad_log_p, hess_log_p, dim: int, steps: int = 35) -> dict:
    x = np.zeros(dim)
    for _ in range(steps):
        g = grad_log_p(x)
        H = hess_log_p(x)
        # Ensure negative-definite Newton step with Levenberg damping
        neg_H = -H
        eig_min = float(np.min(np.linalg.eigvalsh(neg_H)))
        damp = max(1e-6, -eig_min + 1e-3)
        step = np.linalg.solve(neg_H + damp * np.eye(dim), g)
        # Backtracking line search on log_p
        lp0 = log_p(x)
        alpha = 1.0
        for _ls in range(10):
            if log_p(x + alpha * step) >= lp0 - 1e-12:
                break
            alpha *= 0.5
        x = x + alpha * step
        if np.linalg.norm(alpha * step) < 1e-9:
            break
    neg_H = -hess_log_p(x)
    eig_min = float(np.min(np.linalg.eigvalsh(neg_H)))
    damp = max(1e-6, -eig_min + 1e-3)
    cov = np.linalg.inv(neg_H + damp * np.eye(dim))
    return {"mean": x, "std": np.sqrt(np.maximum(np.diag(cov), 1e-12))}

def run_importance_sampling(log_p, dim: int, n_samples: int = 3000, prop_scale: float = 2.5, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    zs = rng.normal(0.0, prop_scale, size=(n_samples, dim))
    log_q = -0.5 * np.sum((zs / prop_scale) ** 2, axis=1)
    log_w = np.array([log_p(z) for z in zs]) - log_q
    log_w -= np.max(log_w)
    w = np.exp(log_w)
    w /= np.sum(w)
    ess = float(1.0 / np.sum(w ** 2))
    mean = np.sum(w[:, None] * zs, axis=0)
    var = np.sum(w[:, None] * ((zs - mean[None, :]) ** 2), axis=0)
    return {"mean": mean, "std": np.sqrt(np.maximum(var, 1e-12)), "ess": ess}

def run_metropolis_hastings(log_p, dim: int, steps: int = 3500, burn: int = 600, step_scale: float = 0.65, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    x = np.zeros(dim)
    lp = log_p(x)
    samples = []
    accepts = 0
    for i in range(steps):
        cand = x + rng.normal(0.0, step_scale, size=dim)
        lp_c = log_p(cand)
        if math.log1p(-rng.random()) < lp_c - lp:
            x, lp = cand, lp_c
            accepts += 1
        if i >= burn:
            samples.append(x.copy())
    arr = np.array(samples)
    ess = float(min(_compute_ess_1d(arr[:, d]) for d in range(dim)))
    std = np.std(arr, axis=0, ddof=1)
    return {"mean": arr.mean(axis=0), "std": std, "accept_rate": accepts / steps, "ess": ess}
