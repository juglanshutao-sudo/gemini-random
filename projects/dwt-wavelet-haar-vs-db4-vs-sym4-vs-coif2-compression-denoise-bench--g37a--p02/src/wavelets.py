import numpy as np

# Exact orthonormal low-pass decomposition filters (normalized to float64 unit L2 norm)
_RAW_FILTERS = {
    "Haar (db1)": np.array([1.0, 1.0]) / np.sqrt(2.0),
    "Daubechies-4 (db4)": np.array([
        -0.010597401785069032, 0.0328830116668852, 0.030841381835560764, -0.18703481171909309,
        -0.027983769416859854, 0.6308807679298589, 0.7148465705529157, 0.2303778133088965,
    ]),
    "Symlet-4 (sym4)": np.array([
        -0.07576571478927333, -0.02963552764599851, 0.49761866763201545, 0.8037387518059161,
        0.29785779560527736, -0.09921954357684722, -0.012603967262037833, 0.0322231006040427,
    ]),
    "Coiflet-2 (coif2)": np.array([
        -0.0007205494453645122, -0.0018232088707029932, 0.0056114348193944995, 0.023680171946334084,
        -0.0594344186464569, -0.0764885990783114, 0.41700518442169254, 0.8127236354455423,
        0.3861100668211622, -0.06737255472196302, -0.04146493678195915, 0.016387336463522112,
    ]),
}
FILTERS = {k: (v / np.linalg.norm(v)) for k, v in _RAW_FILTERS.items()}


def _build_qmf(lo_d: np.ndarray):
    L = len(lo_d)
    hi_d = np.array([((-1) ** k) * lo_d[L - 1 - k] for k in range(L)], dtype=np.float64)
    return lo_d, hi_d


QMF_BANK = {name: _build_qmf(lo) for name, lo in FILTERS.items()}


def dwt_step(x: np.ndarray, lo_d: np.ndarray, hi_d: np.ndarray):
    n = len(x)
    if n % 2 != 0:
        raise ValueError("Signal length must be even for periodic DWT")
    L = len(lo_d)
    idx = (np.arange(0, n, 2)[:, None] - np.arange(L)[None, :]) % n
    return x[idx] @ lo_d, x[idx] @ hi_d


def idwt_step(cA: np.ndarray, cD: np.ndarray, lo_d: np.ndarray, hi_d: np.ndarray):
    half = len(cA)
    n = 2 * half
    L = len(lo_d)
    out = np.zeros(n, dtype=np.float64)
    evens = np.arange(0, n, 2)
    for k in range(L):
        pos = (evens - k) % n
        out[pos] += cA * lo_d[k] + cD * hi_d[k]
    return out


def wavedec(x: np.ndarray, name: str, levels: int = 4):
    if levels < 1:
        raise ValueError("levels must be >= 1")
    cur = np.asarray(x, dtype=np.float64)
    step = 1 << levels
    if len(cur) < step or (len(cur) % step) != 0:
        raise ValueError(f"Signal length {len(cur)} must be a positive multiple of 2^{levels}={step}")
    lo_d, hi_d = QMF_BANK[name]
    coeffs = []
    for _ in range(levels):
        cA, cD = dwt_step(cur, lo_d, hi_d)
        coeffs.append(cD)
        cur = cA
    coeffs.append(cur)
    return coeffs[::-1]


def waverec(coeffs, name: str):
    lo_d, hi_d = QMF_BANK[name]
    cur = coeffs[0]
    for cD in coeffs[1:]:
        cur = idwt_step(cur, cD, lo_d, hi_d)
    return cur


def make_signal(n: int, kind: str = "mixed", seed: int = 42):
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    if kind == "smooth":
        f1 = 5.0 + rng.uniform(-0.5, 0.5)
        f2 = 13.0 + rng.uniform(-1.0, 1.0)
        return np.sin(2 * np.pi * f1 * t) + 0.5 * np.cos(2 * np.pi * f2 * t)
    jump = 0.50 + rng.uniform(-0.08, 0.08)
    peak_c = 0.25 + rng.uniform(-0.05, 0.05)
    chirp_k = 12.0 + rng.uniform(-1.5, 1.5)
    return np.sin(2 * np.pi * (4 * t + chirp_k * t * t)) + 0.8 * (t > jump) - 0.5 * np.exp(-((t - peak_c) / 0.03) ** 2)


def topk_compress(x: np.ndarray, name: str, keep_ratio: float = 0.1, levels: int = 4):
    if not (0.0 < keep_ratio <= 1.0):
        raise ValueError("keep_ratio must be in (0, 1]")
    coeffs = wavedec(x, name, levels=levels)
    flat = np.concatenate(coeffs)
    k = max(1, min(len(flat), int(len(flat) * keep_ratio)))
    thresh = float(np.partition(np.abs(flat), -k)[-k])
    pruned = [np.where(np.abs(c) >= thresh, c, 0.0) for c in coeffs]
    rec = waverec(pruned, name)
    mse = float(np.mean((x - rec) ** 2))
    peak = float(np.max(np.abs(x)))
    if peak == 0.0:
        return rec, 0.0
    psnr = 10.0 * np.log10((peak * peak) / max(mse, 1e-18))
    return rec, psnr


def bayesshrink_denoise(x_noisy: np.ndarray, name: str, levels: int = 4):
    '''BayesShrink level-adaptive soft thresholding using Donoho-Johnstone MAD noise estimate.'''
    coeffs = wavedec(x_noisy, name, levels=levels)
    sigma = float(np.median(np.abs(coeffs[-1])) / 0.6745)
    sigma2 = sigma * sigma
    denoised = [coeffs[0]]
    for c in coeffs[1:]:
        var_y = float(np.mean(c * c))
        sigma_x = np.sqrt(max(var_y - sigma2, 0.0))
        lam = (sigma2 / sigma_x) if sigma_x > 1e-12 else float(np.max(np.abs(c)))
        denoised.append(np.sign(c) * np.maximum(np.abs(c) - lam, 0.0))
    return waverec(denoised, name)
