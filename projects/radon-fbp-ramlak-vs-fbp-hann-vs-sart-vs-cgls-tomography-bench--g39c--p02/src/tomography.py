import numpy as np
from scipy.ndimage import rotate


def make_shepp_phantom(n: int = 48) -> np.ndarray:
    """Discrete 2D Shepp-Logan-like multi-ellipse phantom on [-1, 1]^2."""
    y, x = np.mgrid[-1.0:1.0:complex(0, n), -1.0:1.0:complex(0, n)]
    img = np.zeros((n, n), dtype=np.float64)
    ellipses = [
        (0.0, 0.0, 0.69, 0.92, 0.0, 1.0),
        (0.0, -0.0184, 0.6624, 0.874, 0.0, -0.8),
        (0.22, 0.0, 0.11, 0.31, -18.0, -0.2),
        (-0.22, 0.0, 0.16, 0.41, 18.0, -0.2),
        (0.0, 0.35, 0.21, 0.25, 0.0, 0.1),
        (0.0, 0.10, 0.046, 0.046, 0.0, 0.1),
        (0.0, -0.10, 0.046, 0.046, 0.0, 0.1),
    ]
    for x0, y0, a, b, deg, val in ellipses:
        th = np.deg2rad(deg)
        xr = (x - x0) * np.cos(th) + (y - y0) * np.sin(th)
        yr = -(x - x0) * np.sin(th) + (y - y0) * np.cos(th)
        mask = (xr / a) ** 2 + (yr / b) ** 2 <= 1.0
        img[mask] += val
    return np.clip(img, 0.0, 1.0)


def build_radon_matrix(n: int, n_angles: int) -> np.ndarray:
    """Build exact discrete parallel-beam Radon projection matrix A of shape (n_angles * n, n * n)."""
    angles = np.linspace(0.0, 180.0, n_angles, endpoint=False)
    coords = np.linspace(-(n - 1) / 2.0, (n - 1) / 2.0, n)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    xf = xx.ravel()
    yf = yy.ravel()
    A = np.zeros((n_angles * n, n * n), dtype=np.float64)
    center = (n - 1) / 2.0
    for ai, deg in enumerate(angles):
        th = np.deg2rad(deg)
        t = xf * np.cos(th) + yf * np.sin(th) + center
        i0 = np.floor(t).astype(np.int64)
        frac = t - i0
        row_base = ai * n
        m0 = (i0 >= 0) & (i0 < n)
        m1 = (i0 + 1 >= 0) & (i0 + 1 < n)
        idx0 = np.where(m0)[0]
        idx1 = np.where(m1)[0]
        A[row_base + i0[idx0], idx0] += 1.0 - frac[idx0]
        A[row_base + i0[idx1] + 1, idx1] += frac[idx1]
    return A


def fbp_reconstruct(sinogram: np.ndarray, A: np.ndarray, n: int, window: str = "ramlak") -> np.ndarray:
    """Filtered Backprojection using zero-padded FFT ramp filter (Ram-Lak or Hann) and adjoint A^T."""
    n_angles, det = sinogram.shape
    if det != n:
        raise ValueError("Sinogram detector width must match n")
    n_fft = max(64, 1 << int(np.ceil(np.log2(2 * det))))
    freqs = np.fft.rfftfreq(n_fft)
    ramp = 2.0 * freqs
    if window == "hann":
        ramp = ramp * (0.5 + 0.5 * np.cos(np.pi * freqs / (freqs[-1] + 1e-12)))
    elif window != "ramlak":
        raise ValueError(f"Unknown window: {window}")
    S_fft = np.fft.rfft(sinogram, n=n_fft, axis=1)
    filtered = np.fft.irfft(S_fft * ramp[None, :], n=n_fft, axis=1)[:, :det]
    rec = (A.T @ filtered.ravel()) * (np.pi / (2.0 * n_angles))
    return np.clip(rec.reshape(n, n), 0.0, 1.0)


def sart_reconstruct(sinogram: np.ndarray, A: np.ndarray, n: int, n_iter: int = 25, omega: float = 0.8) -> np.ndarray:
    """Simultaneous Algebraic Reconstruction Technique (SART) with non-negativity projection."""
    b = sinogram.ravel()
    row_sum = np.maximum(np.sum(A, axis=1), 1e-8)
    col_sum = np.maximum(np.sum(A, axis=0), 1e-8)
    x = np.zeros(n * n, dtype=np.float64)
    for _ in range(n_iter):
        res = b - A @ x
        x += omega * (A.T @ (res / row_sum)) / col_sum
        np.clip(x, 0.0, 1.0, out=x)
    return x.reshape(n, n)


def cgls_reconstruct(sinogram: np.ndarray, A: np.ndarray, n: int, n_iter: int = 20, lam: float = 0.2) -> np.ndarray:
    """Tikhonov-regularized Conjugate Gradient Least Squares (CGLS) for tomography."""
    b = sinogram.ravel()
    x = np.zeros(n * n, dtype=np.float64)
    r = b.copy()
    s = A.T @ r - lam * x
    p = s.copy()
    gamma = float(np.dot(s, s))
    for _ in range(n_iter):
        if gamma < 1e-14:
            break
        q = A @ p
        denom = float(np.dot(q, q) + lam * np.dot(p, p))
        if denom < 1e-14:
            break
        alpha = gamma / denom
        x += alpha * p
        r -= alpha * q
        s = A.T @ r - lam * x
        gamma_new = float(np.dot(s, s))
        p = s + (gamma_new / gamma) * p
        gamma = gamma_new
    return np.clip(x.reshape(n, n), 0.0, 1.0)


def rmse(clean: np.ndarray, est: np.ndarray) -> float:
    return float(np.sqrt(np.mean((clean - est) ** 2)))


def pearson_corr(clean: np.ndarray, est: np.ndarray) -> float:
    c = clean.ravel() - np.mean(clean)
    e = est.ravel() - np.mean(est)
    denom = float(np.linalg.norm(c) * np.linalg.norm(e))
    return float(np.dot(c, e) / denom) if denom > 1e-12 else 0.0
