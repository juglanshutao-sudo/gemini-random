"""Posterior Inference: Mean-Field ADVI (reparameterized), Laplace Approximation, Importance Sampling, Metropolis-Hastings."""
import numpy as np

def make_gaussian_target(dim: int, rho: float) -> tuple[np.ndarray, np.ndarray]:
    mu = np.linspace(0.5, -0.5, dim)
    cov = np.full((dim, dim), rho, dtype=float)
    np.fill_diagonal(cov, 1.0)
    return mu, cov

def make_log_prob_gaussian(mu: np.ndarray, cov: np.ndarray):
    prec = np.linalg.inv(cov)
    def log_p(x: np.ndarray) -> float:
        d = x - mu
        return -0.5 * float(d @ prec @ d)
    def grad_log_p(x: np.ndarray) -> np.ndarray:
        return -(prec @ (x - mu))
    def hess_log_p(x: np.ndarray) -> np.ndarray:
        return -prec
    return log_p, grad_log_p, hess_log_p

def run_meanfield_advi(grad_log_p, dim: int, steps: int = 400, lr: float = 0.05, n_mc: int = 16, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    mu = np.zeros(dim)
    log_s = np.zeros(dim)
    m_mu = np.zeros(dim); v_mu = np.zeros(dim)
    m_ls = np.zeros(dim); v_ls = np.zeros(dim)
    for t in range(1, steps + 1):
        eps = rng.normal(size=(n_mc, dim))
        s = np.exp(np.clip(log_s, -5.0, 3.0))
        z = mu + eps * s
        grads = np.array([grad_log_p(zi) for zi in z])
        g_mu = grads.mean(axis=0)
        g_ls = (grads * eps * s).mean(axis=0) + 1.0
        # Adam ascent
        m_mu = 0.9 * m_mu + 0.1 * g_mu; v_mu = 0.999 * v_mu + 0.001 * (g_mu ** 2)
        m_ls = 0.9 * m_ls + 0.1 * g_ls; v_ls = 0.999 * v_ls + 0.001 * (g_ls ** 2)
        mu += lr * (m_mu / (1 - 0.9 ** t)) / (np.sqrt(v_mu / (1 - 0.999 ** t)) + 1e-8)
        log_s += lr * (m_ls / (1 - 0.9 ** t)) / (np.sqrt(v_ls / (1 - 0.999 ** t)) + 1e-8)
    s = np.exp(np.clip(log_s, -5.0, 3.0))
    return {"mean": mu, "std": s, "cov": np.diag(s ** 2)}

def run_laplace(grad_log_p, hess_log_p, dim: int, steps: int = 30) -> dict:
    x = np.zeros(dim)
    for _ in range(steps):
        g = grad_log_p(x)
        H = hess_log_p(x)
        step = np.linalg.solve(-H + 1e-6 * np.eye(dim), g)
        x = x + step
        if float(np.linalg.norm(step)) < 1e-8:
            break
    cov = np.linalg.inv(-hess_log_p(x) + 1e-6 * np.eye(dim))
    return {"mean": x, "std": np.sqrt(np.maximum(np.diag(cov), 1e-12)), "cov": cov}

def run_importance_sampling(log_p, dim: int, n_samples: int = 2000, prop_scale: float = 2.0, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    xs = rng.normal(0.0, prop_scale, size=(n_samples, dim))
    lp = np.array([log_p(x) for x in xs])
    lq = -0.5 * np.sum((xs / prop_scale) ** 2, axis=1)
    lw = lp - lq
    lw -= np.max(lw)
    w = np.exp(lw)
    w /= np.sum(w)
    mean = np.sum(xs * w[:, None], axis=0)
    diff = xs - mean
    cov = (diff * w[:, None]).T @ diff
    return {"mean": mean, "std": np.sqrt(np.maximum(np.diag(cov), 1e-12)), "cov": cov}

def run_metropolis_hastings(log_p, dim: int, n_steps: int = 2500, burn: int = 500, step_scale: float = 0.7, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    x = np.zeros(dim)
    cur = log_p(x)
    samples = []
    for t in range(n_steps):
        prop = x + rng.normal(0.0, step_scale, size=dim)
        p_lp = log_p(prop)
        if np.log(rng.random()) < (p_lp - cur):
            x = prop
            cur = p_lp
        if t >= burn:
            samples.append(x.copy())
    arr = np.asarray(samples)
    cov = np.cov(arr, rowvar=False) if dim > 1 else np.array([[np.var(arr)]])
    return {"mean": arr.mean(axis=0), "std": np.sqrt(np.maximum(np.diag(cov), 1e-12)), "cov": cov}
