import numpy as np
from scipy.signal import savgol_filter, butter, filtfilt
from scipy.ndimage import gaussian_filter1d


def _validate_1d(x: np.ndarray) -> np.ndarray:
    arr = np.asarray(x, dtype=np.float64)
    if arr.ndim != 1 or arr.size < 32:
        raise ValueError("Signal must be 1D with length >= 32")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Signal contains NaN or Inf")
    return arr


def smooth_savgol(x: np.ndarray, window: int = 21, polyorder: int = 3) -> np.ndarray:
    arr = _validate_1d(x)
    if window % 2 == 0 or window <= polyorder:
        raise ValueError("window must be odd and > polyorder")
    return savgol_filter(arr, window_length=window, polyorder=polyorder, mode="interp")


def smooth_butterworth(x: np.ndarray, cutoff: float = 0.08, order: int = 4) -> np.ndarray:
    arr = _validate_1d(x)
    if not (0.0 < cutoff < 1.0):
        raise ValueError("cutoff must be in (0, 1)")
    b, a = butter(order, cutoff, btype="low")
    return filtfilt(b, a, arr)


def smooth_gaussian(x: np.ndarray, sigma: float = 3.5) -> np.ndarray:
    arr = _validate_1d(x)
    if sigma <= 0.0:
        raise ValueError("sigma must be > 0")
    return gaussian_filter1d(arr, sigma=sigma, mode="nearest")


def smooth_moving_avg(x: np.ndarray, window: int = 15) -> np.ndarray:
    arr = _validate_1d(x)
    if window < 1 or window % 2 == 0:
        raise ValueError("window must be positive odd integer")
    pad = window // 2
    padded = np.pad(arr, pad, mode="edge")
    csum = np.cumsum(np.insert(padded, 0, 0.0))
    return (csum[window:] - csum[:-window]) / float(window)


def make_spectroscopy_signal(n: int, noise_sigma: float, seed: int):
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, n)
    c1 = rng.uniform(0.18, 0.24)
    c2 = rng.uniform(0.46, 0.54)
    c3 = rng.uniform(0.75, 0.82)
    clean = (
        1.8 * np.exp(-0.5 * ((t - c1) / 0.014) ** 2)
        + 1.3 * np.exp(-0.5 * ((t - c2) / 0.022) ** 2)
        + 2.1 * np.exp(-0.5 * ((t - c3) / 0.010) ** 2)
        + 0.25 * np.sin(2.0 * np.pi * t)
    )
    noisy = clean + noise_sigma * rng.standard_normal(n)
    peak_idx = int(np.argmax(clean))
    return clean, noisy, peak_idx


def snr_gain_db(clean: np.ndarray, noisy: np.ndarray, est: np.ndarray) -> float:
    e_in = float(np.mean((noisy - clean) ** 2))
    e_out = float(np.mean((est - clean) ** 2))
    if e_out <= 1e-30:
        return 60.0
    return float(10.0 * np.log10(max(e_in, 1e-30) / e_out))


def peak_height_rel_err(clean: np.ndarray, est: np.ndarray, peak_idx: int) -> float:
    lo = max(0, peak_idx - 4)
    hi = min(clean.size, peak_idx + 5)
    true_h = float(clean[peak_idx])
    est_h = float(np.max(est[lo:hi]))
    return abs(est_h - true_h) / max(abs(true_h), 1e-12) * 100.0


SOLVERS = {
    "Savitzky-Golay (p=3)": smooth_savgol,
    "Zero-Phase Butterworth": smooth_butterworth,
    "Gaussian Kernel": smooth_gaussian,
    "Moving Average": smooth_moving_avg,
}
