"""MCMC Samplers: RWMH, HMC, and Dual-Averaging HMC on Centered/Non-Centered Neal's Funnel & Banana."""
from __future__ import annotations
import math
import numpy as np


class TargetDistribution:
    name: str
    dim: int

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        raise NotImplementedError


class CorrelatedBanana(TargetDistribution):
    """Rosenbrock-like 2D banana: x0 ~ N(0, sigma0^2), x1 | x0 ~ N(b*(x0^2 - sigma0^2), 1)."""
    def __init__(self, b: float = 0.25, sigma0: float = 2.0):
        self.name = "correlated_banana"
        self.dim = 2
        self.b = b
        self.sigma0 = sigma0

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        x0, x1 = float(q[0]), float(q[1])
        s2 = self.sigma0 ** 2
        r = x1 - self.b * (x0 * x0 - s2)
        lp = -0.5 * (x0 * x0 / s2 + r * r)
        g0 = -x0 / s2 + 2.0 * self.b * x0 * r
        g1 = -r
        return lp, np.array([g0, g1], dtype=float)


class CenteredNealFunnel(TargetDistribution):
    """y ~ N(0, 3^2), x_i | y ~ N(0, exp(y)) for i=1..d-1."""
    def __init__(self, dim: int = 5):
        self.name = "centered_funnel"
        self.dim = dim

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        y = float(np.clip(q[0], -20.0, 20.0))
        x = q[1:]
        d_x = len(x)
        inv_var = math.exp(-y)
        lp = -0.5 * (y * y) / 9.0 - 0.5 * d_x * y - 0.5 * inv_var * float(np.dot(x, x))
        gy = -y / 9.0 - 0.5 * d_x + 0.5 * inv_var * float(np.dot(x, x))
        gx = -inv_var * x
        grad = np.empty_like(q)
        grad[0] = gy
        grad[1:] = gx
        return lp, grad


class NonCenteredNealFunnel(TargetDistribution):
    """Reparameterized funnel: y ~ N(0, 3^2), z_i ~ N(0, 1); map x_i = exp(y/2) * z_i."""
    def __init__(self, dim: int = 5):
        self.name = "noncentered_funnel"
        self.dim = dim

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        y = float(q[0])
        z = q[1:]
        lp = -0.5 * (y * y) / 9.0 - 0.5 * float(np.dot(z, z))
        grad = np.empty_like(q)
        grad[0] = -y / 9.0
        grad[1:] = -z
        return lp, grad


def compute_ess(chain: np.ndarray) -> float:
    """Initial positive sequence / autocorrelation ESS for 1D chain."""
    x = np.asarray(chain, dtype=float)
    n = len(x)
    if n < 10:
        return float(n)
    x = x - np.mean(x)
    var = float(np.dot(x, x) / n)
    if var <= 1e-14:
        return 1.0
    max_lag = min(n // 2, 200)
    rho_sum = 0.0
    for lag in range(1, max_lag):
        c = float(np.dot(x[:-lag], x[lag:]) / (n * var))
        if c <= 0.0:
            break
        rho_sum += c
    return max(1.0, float(n / (1.0 + 2.0 * rho_sum)))


def compute_rhat(chains: list[np.ndarray]) -> float:
    """Split-chain Gelman-Rubin R-hat for 1D chains."""
    splits = []
    for c in chains:
        mid = len(c) // 2
        if mid >= 4:
            splits.append(c[:mid])
            splits.append(c[mid:2 * mid])
    if len(splits) < 2:
        return 1.0
    m = len(splits)
    n = len(splits[0])
    means = np.array([np.mean(s) for s in splits])
    vars_ = np.array([np.var(s, ddof=1) for s in splits])
    W = float(np.mean(vars_))
    B = float(n * np.var(means, ddof=1))
    if W <= 1e-14:
        return 1.0
    var_hat = ((n - 1.0) / n) * W + B / n
    return math.sqrt(max(1.0, var_hat / W))


def run_rwmh(target: TargetDistribution, n_samples: int, warmup: int, step_size: float, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    q = rng.normal(0.0, 0.5, size=target.dim)
    lp, _ = target.log_prob_and_grad(q)
    samples = np.empty((n_samples, target.dim), dtype=float)
    accepts = 0
    evals = 1
    total = warmup + n_samples
    for i in range(total):
        prop = q + rng.normal(0.0, step_size, size=target.dim)
        prop_lp, _ = target.log_prob_and_grad(prop)
        evals += 1
        if math.isfinite(prop_lp) and math.log(rng.random()) < (prop_lp - lp):
            q, lp = prop, prop_lp
            if i >= warmup:
                accepts += 1
        if i >= warmup:
            samples[i - warmup] = q
    return {
        "samples": samples,
        "accept_rate": accepts / n_samples,
        "divergences": 0,
        "grad_evals": evals,
        "final_step_size": step_size,
    }


def _leapfrog(target: TargetDistribution, q: np.ndarray, p: np.ndarray, eps: float, n_steps: int):
    q = q.copy()
    p = p.copy()
    lp, grad = target.log_prob_and_grad(q)
    evals = 1
    p = p + 0.5 * eps * grad
    for s in range(n_steps):
        q = q + eps * p
        lp, grad = target.log_prob_and_grad(q)
        evals += 1
        if not (math.isfinite(lp) and np.all(np.isfinite(grad))):
            return q, p, -math.inf, evals, True
        if s < n_steps - 1:
            p = p + eps * grad
    p = p + 0.5 * eps * grad
    return q, -p, lp, evals, False


def run_hmc(
    target: TargetDistribution,
    n_samples: int,
    warmup: int,
    step_size: float = 0.15,
    n_leapfrog: int = 10,
    dual_averaging: bool = False,
    target_accept: float = 0.8,
    seed: int = 0,
) -> dict:
    rng = np.random.default_rng(seed)
    q = rng.normal(0.0, 0.5, size=target.dim)
    lp, _ = target.log_prob_and_grad(q)
    evals = 1
    samples = np.empty((n_samples, target.dim), dtype=float)
    accepts = 0
    divergences = 0

    eps = step_size
    mu = math.log(10.0 * eps)
    log_eps_bar = math.log(eps)
    H_bar = 0.0
    gamma = 0.05
    t0 = 10.0
    kappa = 0.75

    total = warmup + n_samples
    for i in range(total):
        p0 = rng.normal(0.0, 1.0, size=target.dim)
        H0 = -lp + 0.5 * float(np.dot(p0, p0))
        q_new, p_new, lp_new, lf_evals, failed = _leapfrog(target, q, p0, eps, n_leapfrog)
        evals += lf_evals
        if failed or not math.isfinite(lp_new):
            alpha = 0.0
            div = True
        else:
            H1 = -lp_new + 0.5 * float(np.dot(p_new, p_new))
            dH = H1 - H0
            div = (not math.isfinite(dH)) or (abs(dH) > 1000.0)
            alpha = 0.0 if div else min(1.0, math.exp(-dH))
        if not div and rng.random() < alpha:
            q, lp = q_new, lp_new
            if i >= warmup:
                accepts += 1
        if i >= warmup and div:
            divergences += 1
        if dual_averaging and i < warmup:
            m = i + 1
            w = 1.0 / (m + t0)
            H_bar = (1.0 - w) * H_bar + w * (target_accept - alpha)
            log_eps = mu - (math.sqrt(m) / gamma) * H_bar
            log_eps = max(math.log(1e-4), min(math.log(2.0), log_eps))
            eps = math.exp(log_eps)
            m_k = m ** (-kappa)
            log_eps_bar = m_k * log_eps + (1.0 - m_k) * log_eps_bar
        elif dual_averaging and i == warmup:
            eps = math.exp(log_eps_bar)
        if i >= warmup:
            samples[i - warmup] = q
    return {
        "samples": samples,
        "accept_rate": accepts / n_samples,
        "divergences": divergences,
        "grad_evals": evals,
        "final_step_size": eps,
    }
