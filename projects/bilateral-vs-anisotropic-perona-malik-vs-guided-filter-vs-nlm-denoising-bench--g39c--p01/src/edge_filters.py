"""Edge-preserving denoising algorithms (V2 hardened & validated)."""
from __future__ import annotations
import math
import numpy as np


def _validate_image(img: np.ndarray, name: str = "img") -> np.ndarray:
    arr = np.asarray(img, dtype=np.float64)
    if arr.ndim != 2 or arr.size == 0:
        raise ValueError(f"{name} must be a non-empty 2D array")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _validate_pos_float(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return float(val)


def _validate_pos_int(val: int, name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or val < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(val)


def make_phantom(n: int = 64, seed: int = 0) -> np.ndarray:
    """Piecewise-smooth geometric phantom with seed-dependent layout & texture."""
    n = _validate_pos_int(n, "n")
    if n < 8:
        raise ValueError("n must be >= 8")
    rng = np.random.default_rng(int(seed))
    y, x = np.mgrid[0:n, 0:n] / float(n)
    img = np.full((n, n), 0.15, dtype=np.float64)
    # Seed-perturbed square & disk so each seed evaluates a distinct instance
    dx1, dy1 = rng.uniform(-0.04, 0.04, size=2)
    dx2, dy2 = rng.uniform(-0.04, 0.04, size=2)
    phase = rng.uniform(0.0, 2.0 * np.pi)
    img[(x > 0.12 + dx1) & (x < 0.48 + dx1) & (y > 0.15 + dy1) & (y < 0.55 + dy1)] = 0.85
    mask_c = (x - (0.70 + dx2)) ** 2 + (y - (0.65 + dy2)) ** 2 < 0.18 ** 2
    img[mask_c] = 0.65
    # Fine diagonal stripe texture in bottom-left
    stripe_mask = (x > 0.10) & (x < 0.45) & (y > 0.65) & (y < 0.90)
    img[stripe_mask] = 0.35 + 0.25 * np.sin(24.0 * (x[stripe_mask] + y[stripe_mask]) + phase)
    # Thin bright bar
    img[(np.abs(y - (0.28 + dy2 * 0.5)) < 0.025) & (x > 0.55) & (x < 0.92)] = 0.95
    return np.clip(img, 0.0, 1.0)


def psnr(clean: np.ndarray, recon: np.ndarray) -> float:
    c = _validate_image(clean, "clean")
    r = _validate_image(recon, "recon")
    if c.shape != r.shape:
        raise ValueError(f"clean shape {c.shape} != recon shape {r.shape}")
    mse = float(np.mean((c - r) ** 2))
    if mse <= 1e-12:
        return 60.0
    return float(10.0 * np.log10(1.0 / mse))


def edge_preservation_index(clean: np.ndarray, recon: np.ndarray) -> float:
    c = _validate_image(clean, "clean")
    r = _validate_image(recon, "recon")
    if c.shape != r.shape:
        raise ValueError(f"clean shape {c.shape} != recon shape {r.shape}")
    gx_c, gy_c = np.diff(c, axis=1), np.diff(c, axis=0)
    gx_r, gy_r = np.diff(r, axis=1), np.diff(r, axis=0)
    g_c = np.concatenate([gx_c.ravel(), gy_c.ravel()])
    g_r = np.concatenate([gx_r.ravel(), gy_r.ravel()])
    num = float(np.dot(g_c, g_r))
    den = float(np.linalg.norm(g_c) * np.linalg.norm(g_r) + 1e-12)
    return float(np.clip(num / den, 0.0, 1.0))


def bilateral_filter(img: np.ndarray, radius: int = 3, sigma_s: float = 2.0, sigma_r: float = 0.15) -> np.ndarray:
    arr = _validate_image(img)
    radius = _validate_pos_int(radius, "radius")
    sigma_s = _validate_pos_float(sigma_s, "sigma_s")
    sigma_r = _validate_pos_float(sigma_r, "sigma_r")
    h, w = arr.shape
    pad = np.pad(arr, radius, mode="reflect")
    num = np.zeros_like(arr)
    den = np.zeros_like(arr)
    inv_2ss = 1.0 / (2.0 * sigma_s * sigma_s)
    inv_2sr = 1.0 / (2.0 * sigma_r * sigma_r)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            ws = math.exp(-(dx * dx + dy * dy) * inv_2ss)
            shifted = pad[radius + dy : radius + dy + h, radius + dx : radius + dx + w]
            wr = np.exp(-((shifted - arr) ** 2) * inv_2sr)
            wt = ws * wr
            num += wt * shifted
            den += wt
    return num / np.maximum(den, 1e-12)


def perona_malik_diffusion(img: np.ndarray, n_iter: int = 12, kappa: float = 0.12, gamma: float = 0.2) -> np.ndarray:
    arr = _validate_image(img)
    n_iter = _validate_pos_int(n_iter, "n_iter")
    kappa = _validate_pos_float(kappa, "kappa")
    gamma = _validate_pos_float(gamma, "gamma")
    if gamma > 0.25:
        raise ValueError("gamma must be <= 0.25 for 2D explicit stability")
    u = arr.copy()
    inv_k2 = 1.0 / (kappa * kappa)
    for _ in range(n_iter):
        p = np.pad(u, 1, mode="edge")
        dN = p[:-2, 1:-1] - u
        dS = p[2:, 1:-1] - u
        dW = p[1:-1, :-2] - u
        dE = p[1:-1, 2:] - u
        cN = 1.0 / (1.0 + (dN * dN) * inv_k2)
        cS = 1.0 / (1.0 + (dS * dS) * inv_k2)
        cW = 1.0 / (1.0 + (dW * dW) * inv_k2)
        cE = 1.0 / (1.0 + (dE * dE) * inv_k2)
        u = u + gamma * (cN * dN + cS * dS + cW * dW + cE * dE)
    return u


def _box_mean(img: np.ndarray, r: int) -> np.ndarray:
    h, w = img.shape
    p = np.pad(img, r, mode="reflect")
    cs = np.cumsum(np.pad(p, ((1, 0), (0, 0)), mode="constant"), axis=0)
    vert = cs[2 * r + 1 :, :] - cs[: -(2 * r + 1), :]
    cs2 = np.cumsum(np.pad(vert, ((0, 0), (1, 0)), mode="constant"), axis=1)
    horiz = cs2[:, 2 * r + 1 :] - cs2[:, : -(2 * r + 1)]
    return horiz / float((2 * r + 1) ** 2)


def guided_filter(img: np.ndarray, radius: int = 3, eps: float = 0.015) -> np.ndarray:
    arr = _validate_image(img)
    radius = _validate_pos_int(radius, "radius")
    eps = _validate_pos_float(eps, "eps")
    mean_I = _box_mean(arr, radius)
    mean_II = _box_mean(arr * arr, radius)
    var_I = np.maximum(mean_II - mean_I * mean_I, 0.0)
    a = var_I / (var_I + eps)
    b = mean_I - a * mean_I
    mean_a = _box_mean(a, radius)
    mean_b = _box_mean(b, radius)
    return mean_a * arr + mean_b


def nlm_filter(img: np.ndarray, search_radius: int = 4, patch_radius: int = 1, h_param: float = 0.12) -> np.ndarray:
    arr = _validate_image(img)
    search_radius = _validate_pos_int(search_radius, "search_radius")
    patch_radius = _validate_pos_int(patch_radius, "patch_radius")
    h_param = _validate_pos_float(h_param, "h_param")
    H, W = arr.shape
    pad = np.pad(arr, search_radius, mode="reflect")
    num = np.zeros_like(arr)
    den = np.zeros_like(arr)
    inv_h2 = 1.0 / (h_param * h_param)
    for dy in range(-search_radius, search_radius + 1):
        for dx in range(-search_radius, search_radius + 1):
            shifted = pad[search_radius + dy : search_radius + dy + H, search_radius + dx : search_radius + dx + W]
            diff2 = (arr - shifted) ** 2
            patch_dist = _box_mean(diff2, patch_radius)
            w = np.exp(-patch_dist * inv_h2)
            num += w * shifted
            den += w
    return num / np.maximum(den, 1e-12)
