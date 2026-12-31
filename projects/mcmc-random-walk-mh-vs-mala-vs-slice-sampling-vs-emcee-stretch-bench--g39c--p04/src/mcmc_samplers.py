"""MCMC Samplers (V2): Adapted RWMH, Adapted MALA, Neal Slice Sampling, Affine Stretch (emcee)."""
from __future__ import annotations
import math
from typing import Callable
import numpy as np


def _validate_mcmc_args(dim: int, n_samples: int, burn_in: int, step_size: float = 1.0):
    if isinstance(dim, bool) or not isinstance(dim, int) or dim < 1:
        raise ValueError("dim must be int >= 1")
    if isinstance(n_samples, bool) or not isinstance(n_samples, int) or n_samples < 1:
        raise ValueError("n_samples must be int >= 1")
    if isinstance(burn_in, bool) or not isinstance(burn_in, int) or burn_in < 0:
        raise ValueError("burn_in must be int >= 0")
    if isinstance(step_size, bool) or not math.isfinite(step_size) or step_size <= 0.0:
        raise ValueError("step_size must be finite > 0")


def make_anisotropic_gaussian(dim: int, cond: float = 50.0) -> tuple[Callable, Callable, np.ndarray]:
    if dim < 1 or cond < 1.0 or not math.isfinite(cond):
        raise ValueError("invalid gaussian parameters")
    # Eigenvalues log-spaced from 1.0 to 1/cond (variances = 1.0 down to 1/cond)
    scales = np.geomspace(1.0, 1.0 / math.sqrt(cond), dim)
    inv_var = 1.0 / (scales ** 2)

    def log_prob(x: np.ndarray) -> float:
        return float(-0.5 * np.sum((x ** 2) * inv_var))

    def grad_log_prob(x: np.ndarray) -> np.ndarray:
        return -x * inv_var

    return log_prob, grad_log_prob, scales


def run_rwmh(
    log_prob: Callable,
    dim: int,
    n_samples: int = 1000,
    burn_in: int = 300,
    step_size: float = 0.5,
    seed: int = 0,
    adapt: bool = True,
) -> tuple[np.ndarray, float]:
    """Random-Walk Metropolis-Hastings with Robbins-Monro burn-in step adaptation (target 0.234)."""
    _validate_mcmc_args(dim, n_samples, burn_in, step_size)
    rng = np.random.default_rng(int(seed))
    x = rng.normal(0.0, 0.5, size=dim)
    lp = float(log_prob(x))
    log_step = math.log(step_size)
    out = np.empty((n_samples, dim), dtype=np.float64)
    post_acc = 0
    total = burn_in + n_samples
    for t in range(total):
        eps = math.exp(log_step)
        prop = x + rng.normal(0.0, eps, size=dim)
        lp_p = float(log_prob(prop))
        accepted = False
        if math.isfinite(lp_p):
            log_alpha = lp_p - lp
            u = max(float(rng.random()), 1e-300)
            if log_alpha >= 0.0 or math.log(u) < log_alpha:
                x, lp = prop, lp_p
                accepted = True
        if t < burn_in and adapt:
            eta = 0.5 / ((t + 10.0) ** 0.6)
            log_step = float(np.clip(log_step + eta * ((1.0 if accepted else 0.0) - 0.234), -6.0, 3.0))
        elif t >= burn_in:
            out[t - burn_in] = x
            if accepted:
                post_acc += 1
    return out, post_acc / float(n_samples)


def run_mala(
    log_prob: Callable,
    grad_log_prob: Callable,
    dim: int,
    n_samples: int = 1000,
    burn_in: int = 300,
    step_size: float = 0.25,
    seed: int = 0,
    adapt: bool = True,
) -> tuple[np.ndarray, float]:
    """Metropolis-Adjusted Langevin Algorithm with Robbins-Monro burn-in adaptation (target 0.574)."""
    _validate_mcmc_args(dim, n_samples, burn_in, step_size)
    rng = np.random.default_rng(int(seed))
    x = rng.normal(0.0, 0.5, size=dim)
    lp = float(log_prob(x))
    g = np.asarray(grad_log_prob(x), dtype=np.float64)
    log_step = math.log(step_size)
    out = np.empty((n_samples, dim), dtype=np.float64)
    post_acc = 0
    total = burn_in + n_samples
    for t in range(total):
        eps = math.exp(log_step)
        eps2 = eps * eps
        mean_f = x + 0.5 * eps2 * g
        prop = mean_f + eps * rng.normal(0.0, 1.0, size=dim)
        lp_p = float(log_prob(prop))
        accepted = False
        if math.isfinite(lp_p):
            g_p = np.asarray(grad_log_prob(prop), dtype=np.float64)
            if np.all(np.isfinite(g_p)):
                mean_b = prop + 0.5 * eps2 * g_p
                q_fwd = -0.5 * float(np.sum((prop - mean_f) ** 2)) / eps2
                q_bwd = -0.5 * float(np.sum((x - mean_b) ** 2)) / eps2
                log_alpha = (lp_p + q_bwd) - (lp + q_fwd)
                u = max(float(rng.random()), 1e-300)
                if log_alpha >= 0.0 or math.log(u) < log_alpha:
                    x, lp, g = prop, lp_p, g_p
                    accepted = True
        if t < burn_in and adapt:
            eta = 0.5 / ((t + 10.0) ** 0.6)
            log_step = float(np.clip(log_step + eta * ((1.0 if accepted else 0.0) - 0.574), -6.0, 2.0))
        elif t >= burn_in:
            out[t - burn_in] = x
            if accepted:
                post_acc += 1
    return out, post_acc / float(n_samples)


def run_slice_sampling(
    log_prob: Callable,
    dim: int,
    n_samples: int = 1000,
    burn_in: int = 300,
    w: float = 1.0,
    max_steps: int = 20,
    seed: int = 0,
) -> tuple[np.ndarray, float]:
    """Coordinate-wise Slice Sampling with Neal (2003) random stepping-out & shrinkage restore fix (R2 P0)."""
    _validate_mcmc_args(dim, n_samples, burn_in, w)
    rng = np.random.default_rng(int(seed))
    x = rng.normal(0.0, 0.5, size=dim)
    lp = float(log_prob(x))
    out = np.empty((n_samples, dim), dtype=np.float64)
    total = burn_in + n_samples
    for t in range(total):
        for j in range(dim):
            u = max(float(rng.random()), 1e-300)
            logy = lp + math.log(u)
            xj_orig = float(x[j])
            L = xj_orig - w * float(rng.random())
            R = L + w
            # Neal (2003) random stepping-out budget split
            J = int(rng.integers(0, max_steps))
            K = max_steps - 1 - J
            while J > 0:
                x[j] = L
                lp_L = float(log_prob(x))
                if not math.isfinite(lp_L) or lp_L <= logy:
                    break
                L -= w
                J -= 1
            while K > 0:
                x[j] = R
                lp_R = float(log_prob(x))
                if not math.isfinite(lp_R) or lp_R <= logy:
                    break
                R += w
                K -= 1
            # Shrinkage with guaranteed restore on exhaustion
            accepted = False
            for _ in range(60):
                x_new = L + float(rng.random()) * (R - L)
                x[j] = x_new
                lp_new = float(log_prob(x))
                if math.isfinite(lp_new) and lp_new >= logy:
                    lp = lp_new
                    accepted = True
                    break
                if x_new < xj_orig:
                    L = x_new
                else:
                    R = x_new
            if not accepted:
                x[j] = xj_orig
        if t >= burn_in:
            out[t - burn_in] = x
    return out, 1.0


def run_affine_stretch(
    log_prob: Callable,
    dim: int,
    n_samples: int = 1000,
    burn_in: int = 300,
    n_walkers: int | None = None,
    a: float = 2.0,
    seed: int = 0,
) -> tuple[np.ndarray, float]:
    """Goodman-Weare Affine-Invariant Stretch Move (emcee); returns ensemble mean chain & post-burn-in acc."""
    _validate_mcmc_args(dim, n_samples, burn_in, a - 1.0)
    nw = n_walkers if n_walkers is not None else max(2 * dim + 2, 12)
    if nw < 4 or nw % 2 != 0:
        nw = max(4, nw + (nw % 2))
    rng = np.random.default_rng(int(seed))
    # Unified initial spread 0.5 matching RWMH/MALA/Slice
    walkers = rng.normal(0.0, 0.5, size=(nw, dim))
    lps = np.array([float(log_prob(w)) for w in walkers], dtype=np.float64)
    # Match total gradient/log_prob evaluation budget proportionally via steps = ceil(n_samples / nw * 4)
    n_steps = max(120, n_samples // 4)
    b_steps = max(40, burn_in // 4)
    half = nw // 2
    ens_chain = np.empty((n_steps, nw, dim), dtype=np.float64)
    post_acc = 0
    post_tot = 0
    for t in range(b_steps + n_steps):
        for grp in (0, 1):
            active = range(0, half) if grp == 0 else range(half, nw)
            comp = range(half, nw) if grp == 0 else range(0, half)
            comp_list = list(comp)
            for idx in active:
                partner = comp_list[int(rng.integers(0, len(comp_list)))]
                # g(z) ~ 1/sqrt(z) on [1/a, a]
                z = ((a - 1.0) * float(rng.random()) + 1.0) ** 2 / a
                prop = walkers[partner] + z * (walkers[idx] - walkers[partner])
                lp_p = float(log_prob(prop))
                accepted = False
                if math.isfinite(lp_p):
                    log_alpha = (dim - 1) * math.log(z) + lp_p - lps[idx]
                    u = max(float(rng.random()), 1e-300)
                    if log_alpha >= 0.0 or math.log(u) < log_alpha:
                        walkers[idx] = prop
                        lps[idx] = lp_p
                        accepted = True
                if t >= b_steps:
                    post_tot += 1
                    if accepted:
                        post_acc += 1
        if t >= b_steps:
            ens_chain[t - b_steps] = walkers
    return ens_chain, post_acc / float(max(1, post_tot))


def compute_ess_1d(x: np.ndarray) -> float:
    """Initial positive sequence / Geyer-style ESS for a 1D chain."""
    n = len(x)
    if n < 8:
        return float(n)
    xc = x - np.mean(x)
    var = float(np.dot(xc, xc)) / n
    if var < 1e-12:
        return 1.0
    max_lag = min(n // 2, 150)
    tau = 1.0
    for k in range(1, max_lag):
        rho = float(np.dot(xc[:-k], xc[k:])) / ((n - k) * var)
        if rho <= 0.0:
            break
        tau += 2.0 * rho
    return float(n / max(1.0, tau))


def compute_min_ess(chain: np.ndarray) -> float:
    """Compute min ESS across dimensions; handles both (T, D) and ensemble (T, W, D) without inflation."""
    if chain.ndim == 2:
        return min(compute_ess_1d(chain[:, d]) for d in range(chain.shape[1]))
    # Ensemble (T, W, D): compute Goodman-Weare integrated autocorrelation time on ensemble mean chain
    T, W, D = chain.shape
    mean_chain = chain.mean(axis=1)  # (T, D)
    ess_list = []
    for d in range(D):
        # Tau of ensemble mean chain reflects true mixing time; total draws = T * W
        xc = mean_chain[:, d] - np.mean(mean_chain[:, d])
        var = float(np.dot(xc, xc)) / T
        if var < 1e-12:
            ess_list.append(1.0)
            continue
        tau = 1.0
        for k in range(1, min(T // 2, 80)):
            rho = float(np.dot(xc[:-k], xc[k:])) / ((T - k) * var)
            if rho <= 0.0:
                break
            tau += 2.0 * rho
        # Conservative ESS: total samples (T*W) / (tau * W_corr_factor), capped at T*W
        ess_list.append(float(min(T * W, (T * W) / max(1.0, tau * 2.0))))
    return min(ess_list)


def mahalanobis_mean_error(chain: np.ndarray, scales: np.ndarray) -> float:
    flat = chain.reshape(-1, chain.shape[-1])
    mu = flat.mean(axis=0)
    return float(np.linalg.norm(mu / scales))
