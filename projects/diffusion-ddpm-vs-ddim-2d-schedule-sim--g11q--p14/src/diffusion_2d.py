"""2D Diffusion Sampler Lab (V2): Exact GMM Score with DDPM (Linear/Cosine) vs DDIM (eta=0, 0.5)."""
import numpy as np


def make_gmm_ring(k=8, radius=3.0, sigma=0.25):
    if k < 1:
        raise ValueError("k must be >= 1")
    if sigma <= 0:
        raise ValueError("sigma must be > 0")
    angles = np.linspace(0, 2 * np.pi, k, endpoint=False)
    means = np.column_stack([radius * np.cos(angles), radius * np.sin(angles)])
    return means, float(sigma)


def beta_schedule(T, kind="linear"):
    if T < 2:
        raise ValueError("T must be >= 2")
    if kind == "linear":
        betas = np.linspace(1e-4, 0.02, T, dtype=np.float64)
        alphas = 1.0 - betas
        abar = np.cumprod(alphas)
        return betas, alphas, abar
    elif kind == "cosine":
        s = 0.008
        steps = np.arange(T + 1, dtype=np.float64)
        f = np.cos(((steps / T) + s) / (1.0 + s) * np.pi * 0.5) ** 2
        abar_full = f / f[0]
        betas = np.clip(1.0 - (abar_full[1:] / abar_full[:-1]), 1e-5, 0.999)
        alphas = 1.0 - betas
        abar = np.cumprod(alphas)
        return betas, alphas, abar
    else:
        raise ValueError(f"Unknown schedule: {kind}")


def exact_eps_pred_gmm(x_t, abar_t, means, sigma0):
    """Exact Bayes-optimal noise prediction eps_hat(x_t, t) for isotropic 2D GMM."""
    if sigma0 <= 0:
        raise ValueError("sigma0 must be > 0")
    var_t = abar_t * (sigma0 ** 2) + (1.0 - abar_t)
    scaled_means = np.sqrt(abar_t) * means
    diff = x_t[:, None, :] - scaled_means[None, :, :]
    log_w = -0.5 * np.sum(diff ** 2, axis=-1) / var_t
    log_w -= np.max(log_w, axis=1, keepdims=True)
    w = np.exp(log_w)
    w /= np.sum(w, axis=1, keepdims=True)
    post_mu_k = (np.sqrt(abar_t) * (sigma0 ** 2) * x_t[:, None, :] + (1.0 - abar_t) * means[None, :, :]) / var_t
    x0_hat = np.sum(w[:, :, None] * post_mu_k, axis=1)
    eps_hat = (x_t - np.sqrt(abar_t) * x0_hat) / np.sqrt(max(1.0 - abar_t, 1e-12))
    return eps_hat, x0_hat


def sample_ddpm(n_samples, T, schedule, means, sigma0, seed=0):
    if n_samples < 1:
        raise ValueError("n_samples must be >= 1")
    if sigma0 <= 0:
        raise ValueError("sigma0 must be > 0")
    rng = np.random.default_rng(seed)
    betas, alphas, abar = beta_schedule(T, schedule)
    x = rng.normal(0.0, 1.0, size=(n_samples, 2))
    for t in range(T - 1, -1, -1):
        eps_hat, _ = exact_eps_pred_gmm(x, abar[t], means, sigma0)
        coef = betas[t] / np.sqrt(max(1.0 - abar[t], 1e-12))
        mean = (x - coef * eps_hat) / np.sqrt(alphas[t])
        if t > 0:
            post_var = betas[t] * (1.0 - abar[t - 1]) / max(1.0 - abar[t], 1e-12)
            x = mean + np.sqrt(max(post_var, 0.0)) * rng.normal(0.0, 1.0, size=x.shape)
        else:
            x = mean
    return x


def sample_ddim(n_samples, T_train, n_steps, schedule, means, sigma0, eta=0.0, seed=0):
    if n_samples < 1:
        raise ValueError("n_samples must be >= 1")
    if sigma0 <= 0:
        raise ValueError("sigma0 must be > 0")
    if not (1 <= n_steps <= T_train):
        raise ValueError("n_steps must satisfy 1 <= n_steps <= T_train")
    if not (0.0 <= eta <= 1.0):
        raise ValueError("eta must be in [0, 1]")
    rng = np.random.default_rng(seed)
    _, _, abar = beta_schedule(T_train, schedule)
    step_idx = np.unique(np.linspace(0, T_train - 1, n_steps, dtype=int))
    x = rng.normal(0.0, 1.0, size=(n_samples, 2))
    for i in range(len(step_idx) - 1, -1, -1):
        t = step_idx[i]
        eps_hat, x0_hat = exact_eps_pred_gmm(x, abar[t], means, sigma0)
        if i == 0:
            x = x0_hat
            break
        t_prev = step_idx[i - 1]
        ab_t, ab_prev = abar[t], abar[t_prev]
        sigma_t = eta * np.sqrt(max((1.0 - ab_prev) / max(1.0 - ab_t, 1e-12) * (1.0 - ab_t / max(ab_prev, 1e-12)), 0.0))
        dir_xt = np.sqrt(max(1.0 - ab_prev - sigma_t ** 2, 0.0)) * eps_hat
        x = np.sqrt(ab_prev) * x0_hat + dir_xt + sigma_t * rng.normal(0.0, 1.0, size=x.shape)
    return x


def rbf_mmd2(X, Y, sigma=1.0):
    if sigma <= 0:
        raise ValueError("sigma must be > 0")
    def kmat(A, B):
        d2 = np.sum((A[:, None, :] - B[None, :, :]) ** 2, axis=-1)
        return np.exp(-d2 / (2.0 * sigma * sigma))
    return float(max(0.0, np.mean(kmat(X, X)) + np.mean(kmat(Y, Y)) - 2.0 * np.mean(kmat(X, Y))))


if __name__ == "__main__":
    means, s0 = make_gmm_ring()
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(means), size=600)
    ref = means[idx] + rng.normal(0, s0, size=(600, 2))
    for label, samples in [
        ("DDPM-linear (T=100)", sample_ddpm(600, 100, "linear", means, s0, seed=1)),
        ("DDPM-cosine (T=100)", sample_ddpm(600, 100, "cosine", means, s0, seed=1)),
        ("DDIM-cosine (20 steps, eta=0)", sample_ddim(600, 200, 20, "cosine", means, s0, eta=0.0, seed=1)),
        ("DDIM-cosine (20 steps, eta=0.5)", sample_ddim(600, 200, 20, "cosine", means, s0, eta=0.5, seed=1)),
    ]:
        print(f"{label:32s} MMD2={rbf_mmd2(samples, ref):.5f}")
