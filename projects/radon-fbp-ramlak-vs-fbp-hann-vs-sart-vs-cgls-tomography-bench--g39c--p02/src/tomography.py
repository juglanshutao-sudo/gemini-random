"""2D Parallel-Beam Radon Tomography (V2: fixed FBP normalization & non-inverse-crime forward)."""
from __future__ import annotations
import math
import numpy as np


def _validate_2d(arr: np.ndarray, name: str = "img") -> np.ndarray:
    a = np.asarray(arr, dtype=np.float64)
    if a.ndim != 2 or a.size == 0 or not np.all(np.isfinite(a)):
        raise ValueError(f"{name} must be a non-empty finite 2D array")
    return a


def make_shepp_phantom(n: int = 32, seed: int = 0) -> np.ndarray:
    if isinstance(n, bool) or not isinstance(n, int) or n < 8:
        raise ValueError("n must be int >= 8")
    rng = np.random.default_rng(int(seed))
    y, x = np.mgrid[-1:1:complex(0, n), -1:1:complex(0, n)]
    img = np.zeros((n, n), dtype=np.float64)
    # Outer ellipse
    img[(x / 0.69) ** 2 + (y / 0.92) ** 2 <= 1.0] = 0.85
    # Inner dark cavity
    img[(x / 0.62) ** 2 + (y / 0.84) ** 2 <= 1.0] = 0.25
    # Seed-jittered lesions
    dx, dy = rng.uniform(-0.04, 0.04, size=2)
    img[((x - 0.22 + dx) / 0.16) ** 2 + ((y + dy) / 0.31) ** 2 <= 1.0] = 0.05
    img[((x + 0.22 - dx) / 0.14) ** 2 + ((y - 0.05) / 0.25) ** 2 <= 1.0] = 0.95
    img[((x) / 0.12) ** 2 + ((y + 0.35 + dy) / 0.14) ** 2 <= 1.0] = 0.70
    return img


def radon_matrix(n: int, n_angles: int) -> tuple[np.ndarray, np.ndarray]:
    """Build discrete parallel-beam Radon system matrix A of shape (n_angles * n, n * n)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 4:
        raise ValueError("n must be int >= 4")
    if isinstance(n_angles, bool) or not isinstance(n_angles, int) or n_angles < 1:
        raise ValueError("n_angles must be int >= 1")
    angles = np.linspace(0.0, np.pi, n_angles, endpoint=False)
    coords = np.linspace(-(n - 1) / 2.0, (n - 1) / 2.0, n)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    A = np.zeros((n_angles * n, n * n), dtype=np.float64)
    # Bilinear ray integration along each projection angle
    for ai, th in enumerate(angles):
        ct, st = math.cos(th), math.sin(th)
        for ti, t in enumerate(coords):
            row = ai * n + ti
            # Sample n points along ray s in [-(n-1)/2, (n-1)/2]
            px = t * ct - coords * st + (n - 1) / 2.0
            py = t * st + coords * ct + (n - 1) / 2.0
            valid = (px >= 0.0) & (px <= n - 1.0001) & (py >= 0.0) & (py <= n - 1.0001)
            if not np.any(valid):
                continue
            vx, vy = px[valid], py[valid]
            x0 = np.floor(vx).astype(int)
            y0 = np.floor(vy).astype(int)
            fx, fy = vx - x0, vy - y0
            w00 = (1.0 - fx) * (1.0 - fy)
            w10 = fx * (1.0 - fy)
            w01 = (1.0 - fx) * fy
            w11 = fx * fy
            np.add.at(A[row], y0 * n + x0, w00)
            np.add.at(A[row], y0 * n + (x0 + 1), w10)
            np.add.at(A[row], (y0 + 1) * n + x0, w01)
            np.add.at(A[row], (y0 + 1) * n + (x0 + 1), w11)
    return A, angles


def radon_forward_oversampled(n: int, n_angles: int, seed: int = 0, oversample: int = 2) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate ground-truth sinogram at 2x spatial resolution to avoid inverse crime."""
    hi_n = n * oversample
    hi_phantom = make_shepp_phantom(hi_n, seed=seed)
    # Downsampled reference phantom on n x n grid
    clean = hi_phantom.reshape(n, oversample, n, oversample).mean(axis=(1, 3))
    angles = np.linspace(0.0, np.pi, n_angles, endpoint=False)
    coords_hi = np.linspace(-(hi_n - 1) / 2.0, (hi_n - 1) / 2.0, hi_n)
    sino_hi = np.zeros((n_angles, hi_n), dtype=np.float64)
    for ai, th in enumerate(angles):
        ct, st = math.cos(th), math.sin(th)
        for ti, t in enumerate(coords_hi):
            px = t * ct - coords_hi * st + (hi_n - 1) / 2.0
            py = t * st + coords_hi * ct + (hi_n - 1) / 2.0
            valid = (px >= 0.0) & (px <= hi_n - 1.0001) & (py >= 0.0) & (py <= hi_n - 1.0001)
            if not np.any(valid):
                continue
            vx, vy = px[valid], py[valid]
            x0 = np.floor(vx).astype(int)
            y0 = np.floor(vy).astype(int)
            fx, fy = vx - x0, vy - y0
            vals = (
                (1.0 - fx) * (1.0 - fy) * hi_phantom[y0, x0]
                + fx * (1.0 - fy) * hi_phantom[y0, x0 + 1]
                + (1.0 - fx) * fy * hi_phantom[y0 + 1, x0]
                + fx * fy * hi_phantom[y0 + 1, x0 + 1]
            )
            # Scale step length ds = 1/oversample so physical line integral matches n-grid units
            sino_hi[ai, ti] = float(np.sum(vals)) / float(oversample)
    # Average detector bins across oversample factor
    sino = sino_hi.reshape(n_angles, n, oversample).mean(axis=2)
    return clean, sino, angles


def fbp_reconstruct(sinogram: np.ndarray, angles: np.ndarray, filter_name: str = "ram-lak", clip: bool = True) -> np.ndarray:
    """Filtered Back-Projection with exact discrete ramp normalization (disk amplitude ~ 1.0)."""
    sino = _validate_2d(sinogram, "sinogram")
    ang = np.asarray(angles, dtype=np.float64)
    n_angles, n = sino.shape
    if ang.ndim != 1 or len(ang) != n_angles or not np.all(np.isfinite(ang)):
        raise ValueError("angles must be 1D finite array matching sinogram rows")
    if filter_name not in ("ram-lak", "hann"):
        raise ValueError("filter_name must be 'ram-lak' or 'hann'")
    # Zero-pad to next power of 2 >= 2*n to prevent circular wrap-around
    n_pad = 1 << int(math.ceil(math.log2(max(64, 2 * n))))
    freqs = np.fft.rfftfreq(n_pad)  # in [0, 0.5]
    # Exact continuous-to-discrete ramp scaling: |omega| = 2*pi*f, factor 1/(2*pi) -> |f| * (pi / n_angles)
    # Note: 2*|f| * (pi / (2*n_angles)) == |f| * (pi / n_angles), fixing the V1 2x amplitude bug!
    filt = freqs.copy()
    if filter_name == "hann":
        filt = filt * (0.5 * (1.0 + np.cos(2.0 * np.pi * freqs)))
    padded = np.zeros((n_angles, n_pad), dtype=np.float64)
    padded[:, :n] = sino
    filtered = np.fft.irfft(np.fft.rfft(padded, axis=1) * filt[None, :], n=n_pad, axis=1)[:, :n]

    coords = np.linspace(-(n - 1) / 2.0, (n - 1) / 2.0, n)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    recon = np.zeros((n, n), dtype=np.float64)
    for ai, th in enumerate(ang):
        t = xx * math.cos(th) + yy * math.sin(th) + (n - 1) / 2.0
        idx = np.clip(t, 0.0, n - 1.0001)
        i0 = np.floor(idx).astype(int)
        frac = idx - i0
        recon += (1.0 - frac) * filtered[ai, i0] + frac * filtered[ai, i0 + 1]
    recon *= (np.pi / float(n_angles))
    return np.clip(recon, 0.0, 1.0) if clip else recon


def sart_reconstruct(A: np.ndarray, sinogram: np.ndarray, n: int, n_iter: int = 25, omega: float = 0.8) -> np.ndarray:
    A = _validate_2d(A, "A")
    sino = _validate_2d(sinogram, "sinogram")
    if isinstance(n_iter, bool) or not isinstance(n_iter, int) or n_iter < 1:
        raise ValueError("n_iter must be int >= 1")
    if isinstance(omega, bool) or not math.isfinite(omega) or not (0.0 < omega < 2.0):
        raise ValueError("omega must be in (0, 2)")
    b = sino.ravel()
    x = np.zeros(n * n, dtype=np.float64)
    row_sum = np.maximum(np.sum(A, axis=1), 1e-8)
    col_sum = np.maximum(np.sum(A, axis=0), 1e-8)
    for _ in range(n_iter):
        res = (b - A @ x) / row_sum
        x = np.clip(x + omega * (A.T @ res) / col_sum, 0.0, 1.0)
    return x.reshape(n, n)


def cgls_reconstruct(A: np.ndarray, sinogram: np.ndarray, n: int, n_iter: int = 20, lam: float = 0.5) -> np.ndarray:
    A = _validate_2d(A, "A")
    sino = _validate_2d(sinogram, "sinogram")
    if isinstance(n_iter, bool) or not isinstance(n_iter, int) or n_iter < 1:
        raise ValueError("n_iter must be int >= 1")
    if isinstance(lam, bool) or not math.isfinite(lam) or lam < 0.0:
        raise ValueError("lam must be finite >= 0")
    b = sino.ravel()
    x = np.zeros(n * n, dtype=np.float64)
    r = b - A @ x
    s = A.T @ r - lam * x
    p = s.copy()
    gamma = float(np.dot(s, s))
    for _ in range(n_iter):
        if gamma < 1e-12:
            break
        q = A @ p
        denom = float(np.dot(q, q) + lam * np.dot(p, p)) + 1e-12
        alpha = gamma / denom
        x = x + alpha * p
        r = r - alpha * q
        s = A.T @ r - lam * x
        gamma_new = float(np.dot(s, s))
        p = s + (gamma_new / (gamma + 1e-12)) * p
        gamma = gamma_new
    return np.clip(x.reshape(n, n), 0.0, 1.0)


def nrmse(clean: np.ndarray, recon: np.ndarray) -> float:
    c = _validate_2d(clean, "clean")
    r = _validate_2d(recon, "recon")
    if c.shape != r.shape:
        raise ValueError("shape mismatch")
    return float(np.linalg.norm(c - r) / (np.linalg.norm(c) + 1e-12))
