import math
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
    if isinstance(window, bool) or not isinstance(window, int) or isinstance(polyorder, bool) or not isinstance(polyorder, int):
        raise TypeError("window and polyorder must be ints")
    if polyorder < 0 or window % 2 == 0 or window <= polyorder or window > arr.size:
        raise ValueError("window must be odd, > polyorder, and <= len(x)")
    return savgol_filter(arr, window_length=window, polyorder=polyorder, mode="interp")


def make_butterworth_filter(cutoff: float = 0.08, order: int = 4):
    if isinstance(order, bool) or not isinstance(order, int) or order < 1:
        raise ValueError("order must be int >= 1")
    if not (math.isfinite(cutoff) and 0.0 < cutoff < 1.0):
        raise ValueError("cutoff must be finite in (0, 1)")
    b, a = butter(order, cutoff, btype="low")

    def _apply(x: np.ndarray) -> np.ndarray:
        arr = _validate_1d(x)
        padlen = 3 * max(len(a), len(b))
        if arr.size <= padlen:
            raise ValueError(f"Signal length {arr.size} must exceed padlen {padlen}")
        return filtfilt(b, a, arr)

    return _apply


def smooth_butterworth(x: np.ndarray, cutoff: float = 0.08, order: int = 4) -> np.ndarray:
    return make_butterworth_filter(cutoff=cutoff, order=order)(x)


def smooth_gaussian(x: np.ndarray, sigma: float = 3.5) -> np.ndarray:
    arr = _validate_1d(x)
    if not (math.isfinite(sigma) and sigma > 0.0):
        raise ValueError("sigma must be finite and > 0")
    return gaussian_filter1d(arr, sigma=sigma, mode="nearest")


def smooth_moving_avg(x: np.ndarray, window: int = 15) -> np.ndarray:
    arr = _validate_1d(x)
    if isinstance(window, bool) or not isinstance(window, int):
        raise TypeError("window must be int")
    if window < 1 or window % 2 == 0 or window > arr.size:
        raise ValueError("window must be positive odd integer <= len(x)")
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
    '''Unbiased peak height relative error evaluated directly at the true peak index.'''
    true_h = float(clean[peak_idx])
    est_h = float(est[peak_idx])
    return abs(est_h - true_h) / max(abs(true_h), 1e-12) * 100.0


def build_matched_solvers(n: int):
    '''Scale filter parameters proportionally with N to preserve physical cutoff bandwidth.'''
    scale = n / 1024.0
    sg_w = max(7, int(round(21 * scale)) | 1)
    ma_w = max(5, int(round(15 * scale)) | 1)
    g_sig = 3.5 * scale
    bw_cut = min(0.45, max(0.01, 0.08 / scale))
    return {
        "Savitzky-Golay (p=3)": lambda x, w=sg_w: smooth_savgol(x, window=w, polyorder=3),
        "Zero-Phase Butterworth": make_butterworth_filter(cutoff=bw_cut, order=4),
        "Gaussian Kernel": lambda x, s=g_sig: smooth_gaussian(x, sigma=s),
        "Moving Average": lambda x, w=ma_w: smooth_moving_avg(x, window=w),
    }


SOLVERS = build_matched_solvers(1024)
