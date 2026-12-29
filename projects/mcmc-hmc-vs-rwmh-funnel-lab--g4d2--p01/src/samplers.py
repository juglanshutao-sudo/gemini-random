"""MCMC Samplers (V2): RWMH, HMC, Dual-Averaging HMC with exact Geyer ESS, cached grads, overflow-safe accept."""
from __future__ import annotations
import math
import numpy as np


class TargetDistribution:
    name: str
    dim: int

    def log_prob(self, q: np.ndarray) -> float:
        lp, _ = self.log_prob_and_grad(q)
        return lp

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        raise NotImplementedError


class CorrelatedBanana(TargetDistribution):
    """Rosenbrock-like 2D banana: x0 ~ N(0, sigma0^2), x1 | x0 ~ N(b*(x0^2 - sigma0^2), 1)."""
    def __init__(self, b: float = 0.25, sigma0: float = 2.0):
        self.name = "correlated_banana"
        self.dim = 2
        self.b = b
        self.sigma0 = sigma0

    def log_prob(self, q: np.ndarray) -> float:
        x0, x1 = float(q[0]), float(q[1])
        s2 = self.sigma0 ** 2
        r = x1 - self.b * (x0 * x0 - s2)
        return -0.5 * (x0 * x0 / s2 + r * r)

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        x0, x1 = float(q[0]), float(q[1])
        s2 = self.sigma0 ** 2
        r = x1 - self.b * (x0 * x0 - s2)
        lp = -0.5 * (x0 * x0 / s2 + r * r)
        g0 = -x0 / s2 + 2.0 * self.b * x0 * r
        g1 = -r
        return lp, np.array([g0, g1], dtype=float)


class CenteredNealFunnel(TargetDistribution):
    """y ~ N(0, 3^2), x_i | y ~ N(0, exp(y)) for i=1..d-1 (exact unclipped gradient with overflow guard)."""
    def __init__(self, dim: int = 5):
        self.name = "centered_funnel"
        self.dim = dim

    def log_prob(self, q: np.ndarray) -> float:
        y = float(q[0])
        if abs(y) > 40.0:
            return -math.inf
        x = q[1:]
        inv_var = math.exp(-y)
        return -0.5 * (y * y) / 9.0 - 0.5 * len(x) * y - 0.5 * inv_var * float(np.dot(x, x))

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        y = float(q[0])
        if abs(y) > 40.0:
            return -math.inf, np.full_like(q, np.nan, dtype=float)
        x = q[1:]
        d_x = len(x)
        inv_var = math.exp(-y)
        x2 = float(np.dot(x, x))
        lp = -0.5 * (y * y) / 9.0 - 0.5 * d_x * y - 0.5 * inv_var * x2
        gy = -y / 9.0 - 0.5 * d_x + 0.5 * inv_var * x2
        gx = -inv_var * x
        grad = np.empty_like(q, dtype=float)
        grad[0] = gy
        grad[1:] = gx
        return lp, grad


class NonCenteredNealFunnel(TargetDistribution):
    """Reparameterized funnel: y ~ N(0, 3^2), z_i ~ N(0, 1)."""
    def __init__(self, dim: int = 5):
        self.name = "noncentered_funnel"
        self.dim = dim

    def log_prob(self, q: np.ndarray) -> float:
        y = float(q[0])
        z = q[1:]
        return -0.5 * (y * y) / 9.0 - 0.5 * float(np.dot(z, z))

    def log_prob_and_grad(self, q: np.ndarray) -> tuple[float, np.ndarray]:
        y = float(q[0])
        z = q[1:]
        lp = -0.5 * (y * y) / 9.0 - 0.5 * float(np.dot(z, z))
        grad = np.empty_like(q, dtype=float)
        grad[0] = -y / 9.0
        grad[1:] = -z
        return lp, grad


def compute_ess(chain: np.ndarray) -> float:
    """Geyer's initial positive pair sequence ESS for 1D chain (no hard 200-lag cap)."""
    x = np.asarray(chain, dtype=float)
    n = len(x)
    if n < 4:
        return float(n)
    x = x - np.mean(x)
    var = float(np.dot(x, x) / n)
    if var <= 1e-14:
        return 1.0
    # FFT autocorrelation for speed
    fft_len = 1 << (2 * n - 1).bit_length()
    f = np.fft.rfft(x, n=fft_len)
    acf = np.fft.irfft(f * np.conjugate(f), n=fft_len)[:n] / (n * var)
    # Pair consecutive lags: P_k = rho_{2k} + rho_{2k+1}, stop when P_k <= 0
    tau = -1.0
    max_pairs = (n - 1) // 2
    for k in range(max_pairs):
        pair = float(acf[2 * k] + acf[2 * k + 1])
        if pair <= 0.0:
            break
        tau += 2.0 * pair
    tau = max(1.0, tau)
    return max(1.0, min(float(n), float(n / tau)))


def compute_rhat(chains: list[np.ndarray]) -> float:
    """Split-chain Gelman-Rubin R-hat with equal-length validation."""
    if not chains:
        raise ValueError("chains must be non-empty")
    lengths = {len(c) for c in chains}
    if len(lengths) != 1:
        raise ValueError(f"All chains must have equal length, got {sorted(lengths)}")
    splits = []
    for c in chains:
        mid = len(c) // 2
        if mid >= 4:
            splits.append(np.asarray(c[:mid], dtype=float))
            splits.append(np.asarray(c[mid:2 * mid], dtype=float))
    if len(splits) < 2:
        return 1.0
    n = len(splits[0])
    means = np.array([np.mean(s) for s in splits])
    vars_ = np.array([np.var(s, ddof=1) for s in splits])
    W = float(np.mean(vars_))
    B = float(n * np.var(means, ddof=1))
    if W <= 1e-14:
        return 1.0 if B <= 1e-14 else math.inf
    var_hat = ((n - 1.0) / n) * W + B / n
    return math.sqrt(max(1.0, var_hat / W))


def run_rwmh(target: TargetDistribution, n_samples: int, warmup: int, step_size: float, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    q = rng.normal(0.0, 0.5, size=target.dim)
    lp = target.log_prob(q)
    samples = np.empty((n_samples, target.dim), dtype=float)
    accepts = 0
    post_evals = 0
    total = warmup + n_samples
    for i in range(total):
        prop = q + rng.normal(0.0, step_size, size=target.dim)
        prop_lp = target.log_prob(prop)
        if i >= warmup:
            post_evals += 1
        if math.isfinite(prop_lp) and math.log(max(rng.random(), 1e-300)) < (prop_lp - lp):
            q, lp = prop, prop_lp
            if i >= warmup:
                accepts += 1
        if i >= warmup:
            samples[i - warmup] = q
    return {
        "samples": samples,
        "accept_rate": accepts / n_samples,
        "divergences": 0,
        "post_evals": post_evals,
        "final_step_size": step_size,
    }


def _leapfrog_cached(target: TargetDistribution, q: np.ndarray, grad0: np.ndarray, p: np.ndarray, eps: float, n_steps: int):
    q = q.copy()
    p = p + 0.5 * eps * grad0
    evals = 0
    lp = -math.inf
    grad = grad0
    for s in range(n_steps):
        q = q + eps * p
        lp, grad = target.log_prob_and_grad(q)
        evals += 1
        if not (math.isfinite(lp) and np.all(np.isfinite(grad))):
            return q, p, -math.inf, grad, evals, True
        if s < n_steps - 1:
            p = p + eps * grad
    p = p + 0.5 * eps * grad
    return q, -p, lp, grad, evals, False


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
    lp, grad = target.log_prob_and_grad(q)
    samples = np.empty((n_samples, target.dim), dtype=float)
    accepts = 0
    divergences = 0
    post_evals = 0

    eps = step_size
    mu = math.log(10.0 * eps)
    log_eps_bar = math.log(eps)
    H_bar = 0.0
    gamma = 0.05
    t0 = 10.0
    kappa = 0.75

    total = warmup + n_samples
    for i in range(total):
        # Fix dual-averaging off-by-one: lock smoothed step size BEFORE first post-warmup draw
        if dual_averaging and i == warmup:
            eps = math.exp(log_eps_bar)
        p0 = rng.normal(0.0, 1.0, size=target.dim)
        H0 = -lp + 0.5 * float(np.dot(p0, p0))
        q_new, p_new, lp_new, grad_new, lf_evals, failed = _leapfrog_cached(target, q, grad, p0, eps, n_leapfrog)
        if i >= warmup:
            post_evals += lf_evals
        if failed or not math.isfinite(lp_new):
            alpha = 0.0
            div = True
        else:
            H1 = -lp_new + 0.5 * float(np.dot(p_new, p_new))
            dH = H1 - H0
            div = (not math.isfinite(dH)) or (abs(dH) > 1000.0)
            # Overflow-safe acceptance probability
            alpha = 0.0 if div else math.exp(min(0.0, -dH))
        if not div and rng.random() < alpha:
            q, lp, grad = q_new, lp_new, grad_new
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
        if i >= warmup:
            samples[i - warmup] = q
    return {
        "samples": samples,
        "accept_rate": accepts / n_samples,
        "divergences": divergences,
        "post_evals": post_evals,
        "final_step_size": eps,
    }
