"""1D Signal Denoisers (V2): Savitzky-Golay, Zero-Phase Butterworth, Rolling Median, and Condat TV-1D."""
import numpy as np
from scipy.signal import savgol_filter, butter, filtfilt, medfilt


def _validate_signal(y: np.ndarray) -> np.ndarray:
    arr = np.asarray(y, dtype=float)
    if arr.size > 0 and not np.all(np.isfinite(arr)):
        raise ValueError("Input signal contains NaN or Inf.")
    return arr


def denoise_savgol(y: np.ndarray, window: int = 21, polyorder: int = 3) -> np.ndarray:
    arr = _validate_signal(y)
    if arr.size < 3:
        return arr.copy()
    p = min(int(polyorder), max(0, arr.size - 2))
    w = max(p + 2, int(window))
    if w % 2 == 0:
        w += 1
    w = min(w, arr.size if arr.size % 2 == 1 else arr.size - 1)
    if w <= p or w < 3:
        return arr.copy()
    return savgol_filter(arr, window_length=w, polyorder=p)


def denoise_butterworth(y: np.ndarray, cutoff: float = 0.08, order: int = 4) -> np.ndarray:
    arr = _validate_signal(y)
    min_len = 3 * (order + 1) + 1
    if arr.size < min_len:
        return arr.copy()
    wn = float(np.clip(cutoff, 1e-3, 0.99))
    b, a = butter(order, wn, btype="low")
    return filtfilt(b, a, arr)


def denoise_median(y: np.ndarray, kernel_size: int = 11) -> np.ndarray:
    arr = _validate_signal(y)
    if arr.size == 0:
        return arr.copy()
    k = max(3, int(kernel_size))
    if k % 2 == 0:
        k += 1
    k = min(k, arr.size if arr.size % 2 == 1 else max(1, arr.size - 1))
    return medfilt(arr, kernel_size=k)


def denoise_tv1d_condat(y: np.ndarray, lam: float = 0.8) -> np.ndarray:
    """Exact O(N) direct 1D Total Variation (ROF) denoiser (Condat 2013 taut-string algorithm)."""
    arr = _validate_signal(y)
    n = len(arr)
    if n == 0 or lam <= 0.0:
        return arr.copy()
    x = np.empty(n, dtype=float)
    k = k0 = kplus = kminus = 0
    vmin = arr[0] - lam
    vmax = arr[0] + lam
    umin = lam
    umax = -lam
    while True:
        if k == n - 1:
            if umin < 0.0:
                while k0 <= kminus:
                    x[k0] = vmin
                    k0 += 1
                k = k0 = kminus = kplus = kminus + 1
                if k >= n:
                    break
                vmin = arr[k]
                vmax = arr[k] + 2.0 * lam
                umin = lam
                umax = -lam
            elif umax > 0.0:
                while k0 <= kplus:
                    x[k0] = vmax
                    k0 += 1
                k = k0 = kminus = kplus = kplus + 1
                if k >= n:
                    break
                vmin = arr[k] - 2.0 * lam
                vmax = arr[k]
                umin = lam
                umax = -lam
            else:
                val = vmin + umin / (k - k0 + 1)
                while k0 <= k:
                    x[k0] = val
                    k0 += 1
                break
            continue

        yk1 = arr[k + 1]
        if yk1 + umin < vmin - lam:
            while k0 <= kminus:
                x[k0] = vmin
                k0 += 1
            k = k0 = kminus = kplus = kminus + 1
            vmin = arr[k]
            vmax = arr[k] + 2.0 * lam
            umin = lam
            umax = -lam
        elif yk1 + umax > vmax + lam:
            while k0 <= kplus:
                x[k0] = vmax
                k0 += 1
            k = k0 = kminus = kplus = kplus + 1
            vmin = arr[k] - 2.0 * lam
            vmax = arr[k]
            umin = lam
            umax = -lam
        else:
            k += 1
            umin += arr[k] - vmin
            umax += arr[k] - vmax
            if umin >= lam:
                vmin += (umin - lam) / (k - k0 + 1)
                umin = lam
                kminus = k
            if umax <= -lam:
                vmax += (umax + lam) / (k - k0 + 1)
                umax = -lam
                kplus = k
    return x
