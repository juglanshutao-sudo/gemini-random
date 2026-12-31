import numpy as np


def make_anisotropic_gaussian(d: int, kappa: float = 20.0, seed: int = 0):
    """Build correlated anisotropic d-D Gaussian with condition number kappa."""
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.normal(size=(d, d)))
    eigs = np.geomspace(1.0, kappa, d)
    cov = Q @ np.diag(eigs) @ Q.T
    prec = Q @ np.diag(1.0 / eigs) @ Q.T
    chol = np.linalg.cholesky(cov)

    def logp(x: np.ndarray) -> float:
        return -0.5 * float(x @ (prec @ x))

    def grad_logp(x: np.ndarray) -> np.ndarray:
        return -(prec @ x)

    return logp, grad_logp, cov, prec, chol


def effective_sample_size(chain: np.ndarray) -> float:
    """Minimum lag-window autocorrelation ESS across coordinates via FFT."""
    n, d = chain.shape
    if n < 8:
        return 1.0
    min_ess = float(n)
    for j in range(d):
        x = chain[:, j] - np.mean(chain[:, j])
        var = float(np.dot(x, x) / n)
        if var < 1e-15:
            continue
        f = np.fft.rfft(x, n=2 * n)
        acf = np.fft.irfft(f * np.conj(f))[:n] / (n * var)
        # Initial positive sequence (Geyer 1992)
        tau = 1.0
        max_lag = min(n // 2, 200)
        for k in range(1, max_lag, 2):
            if k + 1 >= n:
                break
            pair = acf[k] + acf[k + 1]
            if pair <= 0.0:
                break
            tau += 2.0 * pair
        min_ess = min(min_ess, n / max(1.0, tau))
    return float(max(1.0, min_ess))


def run_rwmh(logp, d: int, n_samples: int = 1200, burn: int = 200, step: float | None = None, seed: int = 0):
    rng = np.random.default_rng(seed)
    sigma = step if step is not None else 2.38 / np.sqrt(d)
    x = rng.normal(0.0, 0.5, size=d)
    lp = logp(x)
    out = np.empty((n_samples, d), dtype=np.float64)
    acc = 0
    total = n_samples + burn
    for t in range(total):
        prop = x + rng.normal(0.0, sigma, size=d)
        lp_prop = logp(prop)
        if np.log(rng.random()) < (lp_prop - lp):
            x, lp = prop, lp_prop
            acc += 1
        if t >= burn:
            out[t - burn] = x
    return out, acc / total


def run_mala(logp, grad_logp, d: int, n_samples: int = 1200, burn: int = 200, step: float | None = None, seed: int = 0):
    rng = np.random.default_rng(seed)
    eps = step if step is not None else 0.7 / (d ** (1.0 / 6.0))
    x = rng.normal(0.0, 0.5, size=d)
    lp = logp(x)
    g = grad_logp(x)
    out = np.empty((n_samples, d), dtype=np.float64)
    acc = 0
    total = n_samples + burn
    inv_2e2 = 0.5 / (eps * eps)
    for t in range(total):
        mu_f = x + 0.5 * (eps * eps) * g
        prop = mu_f + eps * rng.normal(size=d)
        lp_prop = logp(prop)
        g_prop = grad_logp(prop)
        mu_b = prop + 0.5 * (eps * eps) * g_prop
        log_q_f = -np.sum((prop - mu_f) ** 2) * inv_2e2
        log_q_b = -np.sum((x - mu_b) ** 2) * inv_2e2
        if np.log(rng.random()) < (lp_prop + log_q_b - lp - log_q_f):
            x, lp, g = prop, lp_prop, g_prop
            acc += 1
        if t >= burn:
            out[t - burn] = x
    return out, acc / total


def run_slice_sampling(logp, d: int, n_samples: int = 600, burn: int = 100, w: float = 2.0, seed: int = 0):
    """Coordinate-wise stepping-out univariate slice sampler (Neal 2003)."""
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 0.5, size=d)
    lp = logp(x)
    out = np.empty((n_samples, d), dtype=np.float64)
    total = n_samples + burn
    for t in range(total):
        for j in range(d):
            logy = lp + np.log(rng.random())
            u = rng.random() * w
            L = x[j] - u
            R = L + w
            xj_orig = x[j]
            # Step out
            for _ in range(20):
                x[j] = L
                if logp(x) <= logy:
                    break
                L -= w
            for _ in range(20):
                x[j] = R
                if logp(x) <= logy:
                    break
                R += w
            # Shrinkage
            for _ in range(40):
                cand = rng.uniform(L, R)
                x[j] = cand
                lp_c = logp(x)
                if lp_c >= logy:
                    lp = lp_c
                    break
                if cand < xj_orig:
                    L = cand
                else:
                    R = cand
        if t >= burn:
            out[t - burn] = x
    return out, 1.0


def run_affine_stretch(logp, d: int, n_samples: int = 1200, burn: int = 200, a: float = 2.0, seed: int = 0):
    """Goodman-Weare affine-invariant ensemble stretch move (emcee-style)."""
    rng = np.random.default_rng(seed)
    n_walkers = max(2 * d + 2, 10)
    n_steps = max(40, n_samples // n_walkers)
    n_burn = max(15, burn // n_walkers)
    walkers = rng.normal(0.0, 1.0, size=(n_walkers, d))
    lps = np.array([logp(w) for w in walkers], dtype=np.float64)
    kept = []
    acc = 0
    total_props = 0
    half = n_walkers // 2
    for step_idx in range(n_steps + n_burn):
        for active, comp in [(range(0, half), range(half, n_walkers)), (range(half, n_walkers), range(0, half))]:
            comp_arr = np.fromiter(comp, dtype=np.int64)
            for i in active:
                j = int(rng.choice(comp_arr))
                u = rng.random()
                z = ((a - 1.0) * u + 1.0) ** 2 / a
                prop = walkers[j] + z * (walkers[i] - walkers[j])
                lp_prop = logp(prop)
                total_props += 1
                if np.log(rng.random()) < ((d - 1) * np.log(z) + lp_prop - lps[i]):
                    walkers[i] = prop
                    lps[i] = lp_prop
                    acc += 1
        if step_idx >= n_burn:
            kept.append(walkers.copy())
    # Flatten ensemble preserving walker-0 chain for ESS or average ESS across walkers
    chain_3d = np.stack(kept, axis=0)  # (n_steps, n_walkers, d)
    flat = chain_3d.reshape(-1, d)
    return flat, acc / max(1, total_props), chain_3d
