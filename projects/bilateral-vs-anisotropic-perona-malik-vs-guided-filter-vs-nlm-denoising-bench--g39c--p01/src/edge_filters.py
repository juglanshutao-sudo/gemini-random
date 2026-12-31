import numpy as np
from scipy.ndimage import uniform_filter


def make_phantom(n: int = 64, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Generate a piecewise-smooth 2D phantom with sharp geometric edges and an edge mask."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    img = np.full((n, n), 0.15, dtype=np.float64)
    # Disk + rotated rectangle + smooth Gaussian hill inside disk
    disk = ((x - 0.35) ** 2 + (y - 0.40) ** 2) <= 0.22 ** 2
    img[disk] = 0.75 + 0.15 * np.sin(6.0 * (x[disk] - 0.35))
    rect = (x >= 0.55) & (x <= 0.85) & (y >= 0.20) & (y <= 0.78)
    img[rect] = 0.50
    inner = ((x - 0.70) ** 2 + (y - 0.50) ** 2) <= 0.10 ** 2
    img[inner] = 0.92
    # True gradient magnitude mask for edge-preservation index
    gx = np.abs(np.diff(img, axis=1, prepend=img[:, :1]))
    gy = np.abs(np.diff(img, axis=0, prepend=img[:1, :]))
    edge_mask = (gx + gy) > 0.08
    return img, edge_mask


def psnr(clean: np.ndarray, est: np.ndarray) -> float:
    mse = float(np.mean((clean - est) ** 2))
    if mse <= 1e-15:
        return 100.0
    return float(10.0 * np.log10(1.0 / mse))


def edge_preservation_index(clean: np.ndarray, est: np.ndarray, edge_mask: np.ndarray) -> float:
    """Gradient magnitude retention ratio on true edges (1.0 = perfect, <1 = over-smoothed)."""
    gx_c = np.diff(clean, axis=1, prepend=clean[:, :1])
    gy_c = np.diff(clean, axis=0, prepend=clean[:1, :])
    gx_e = np.diff(est, axis=1, prepend=est[:, :1])
    gy_e = np.diff(est, axis=0, prepend=est[:1, :])
    gc = np.hypot(gx_c, gy_c)[edge_mask]
    ge = np.hypot(gx_e, gy_e)[edge_mask]
    if gc.size == 0 or np.linalg.norm(gc) < 1e-12 or np.linalg.norm(ge) < 1e-12:
        return 0.0
    corr = float(np.dot(gc, ge) / (np.linalg.norm(gc) * np.linalg.norm(ge)))
    ratio = float(min(np.mean(ge) / (np.mean(gc) + 1e-12), np.mean(gc) / (np.mean(ge) + 1e-12)))
    return float(0.5 * (max(0.0, corr) + ratio))


def bilateral_filter(img: np.ndarray, radius: int = 3, sigma_s: float = 2.0, sigma_r: float = 0.18) -> np.ndarray:
    img = np.asarray(img, dtype=np.float64)
    if img.ndim != 2 or radius < 1 or sigma_s <= 0 or sigma_r <= 0:
        raise ValueError("Invalid bilateral filter parameters")
    pad = np.pad(img, radius, mode="reflect")
    h, w = img.shape
    num = np.zeros_like(img)
    den = np.zeros_like(img)
    inv_2s2 = 0.5 / (sigma_s * sigma_s)
    inv_2r2 = 0.5 / (sigma_r * sigma_r)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            ws = np.exp(-(dx * dx + dy * dy) * inv_2s2)
            patch = pad[radius + dy : radius + dy + h, radius + dx : radius + dx + w]
            diff = patch - img
            wt = ws * np.exp(-(diff * diff) * inv_2r2)
            num += wt * patch
            den += wt
    return num / np.maximum(den, 1e-12)


def perona_malik_diffusion(img: np.ndarray, n_iter: int = 12, kappa: float = 0.15, gamma: float = 0.18) -> np.ndarray:
    u = np.asarray(img, dtype=np.float64).copy()
    if u.ndim != 2 or n_iter < 1 or kappa <= 0 or not (0 < gamma <= 0.25):
        raise ValueError("Invalid Perona-Malik parameters")
    inv_k2 = 1.0 / (kappa * kappa)
    for _ in range(n_iter):
        dN = np.zeros_like(u); dN[1:, :] = u[:-1, :] - u[1:, :]
        dS = np.zeros_like(u); dS[:-1, :] = u[1:, :] - u[:-1, :]
        dW = np.zeros_like(u); dW[:, 1:] = u[:, :-1] - u[:, 1:]
        dE = np.zeros_like(u); dE[:, :-1] = u[:, 1:] - u[:, :-1]
        cN = 1.0 / (1.0 + dN * dN * inv_k2)
        cS = 1.0 / (1.0 + dS * dS * inv_k2)
        cW = 1.0 / (1.0 + dW * dW * inv_k2)
        cE = 1.0 / (1.0 + dE * dE * inv_k2)
        u += gamma * (cN * dN + cS * dS + cW * dW + cE * dE)
    return u


def guided_filter(img: np.ndarray, radius: int = 3, eps: float = 0.025) -> np.ndarray:
    I = np.asarray(img, dtype=np.float64)
    if I.ndim != 2 or radius < 1 or eps <= 0:
        raise ValueError("Invalid guided filter parameters")
    size = 2 * radius + 1
    mean_I = uniform_filter(I, size=size, mode="reflect")
    corr_I = uniform_filter(I * I, size=size, mode="reflect")
    var_I = np.maximum(corr_I - mean_I * mean_I, 0.0)
    a = var_I / (var_I + eps)
    b = mean_I - a * mean_I
    mean_a = uniform_filter(a, size=size, mode="reflect")
    mean_b = uniform_filter(b, size=size, mode="reflect")
    return mean_a * I + mean_b


def nlm_filter(img: np.ndarray, patch_radius: int = 1, search_radius: int = 4, h_param: float = 0.14) -> np.ndarray:
    """Vectorized 2D Non-Local Means using integral/box patch distances."""
    I = np.asarray(img, dtype=np.float64)
    if I.ndim != 2 or patch_radius < 1 or search_radius < 1 or h_param <= 0:
        raise ValueError("Invalid NLM parameters")
    h, w = I.shape
    pad_I = np.pad(I, search_radius, mode="reflect")
    psize = 2 * patch_radius + 1
    inv_h2 = 1.0 / (h_param * h_param)
    num = np.zeros_like(I)
    den = np.zeros_like(I)
    max_w = np.zeros_like(I)
    for dy in range(-search_radius, search_radius + 1):
        for dx in range(-search_radius, search_radius + 1):
            if dx == 0 and dy == 0:
                continue
            shifted = pad_I[search_radius + dy : search_radius + dy + h, search_radius + dx : search_radius + dx + w]
            sq_diff = (I - shifted) ** 2
            patch_dist = uniform_filter(sq_diff, size=psize, mode="reflect")
            wt = np.exp(-patch_dist * inv_h2)
            num += wt * shifted
            den += wt
            max_w = np.maximum(max_w, wt)
    # Center pixel gets max neighbor weight (Buades et al. 2005)
    c_w = np.maximum(max_w, 1e-6)
    num += c_w * I
    den += c_w
    return num / np.maximum(den, 1e-12)
