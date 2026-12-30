"""1D Signal Denoisers: Savitzky-Golay, Zero-Phase Butterworth, Rolling Median, and Condat TV-1D."""
import numpy as np
from scipy.signal import savgol_filter, butter, filtfilt, medfilt


def denoise_savgol(y: np.ndarray, window: int = 21, polyorder: int = 3) -> np.ndarray:
    w = max(polyorder + 2, int(window))
    if w % 2 == 0:
        w += 1
    w = min(w, len(y) if len(y) % 2 == 1 else len(y) - 1)
    return savgol_filter(np.asarray(y, dtype=float), window_length=w, polyorder=polyorder)


def denoise_butterworth(y: np.ndarray, cutoff: float = 0.08, order: int = 4) -> np.ndarray:
    y = np.asarray(y, dtype=float)
    wn = float(np.clip(cutoff, 1e-3, 0.99))
    b, a = butter(order, wn, btype="low")
    return filtfilt(b, a, y)


def denoise_median(y: np.ndarray, kernel_size: int = 11) -> np.ndarray:
    k = max(3, int(kernel_size))
    if k % 2 == 0:
        k += 1
    return medfilt(np.asarray(y, dtype=float), kernel_size=k)


def denoise_tv1d_condat(y: np.ndarray, lam: float = 0.8) -> np.ndarray:
    """Exact O(N) direct 1D Total Variation (ROF) denoiser (Condat 2013 taut-string algorithm)."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    if n == 0 or lam <= 0.0:
        return y.copy()
    x = np.empty(n, dtype=float)
    k = k0 = kplus = kminus = 0
    vmin = y[0] - lam
    vmax = y[0] + lam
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
                vmin = y[k]
                vmax = y[k] + 2.0 * lam
                umin = lam
                umax = -lam
            elif umax > 0.0:
                while k0 <= kplus:
                    x[k0] = vmax
                    k0 += 1
                k = k0 = kminus = kplus = kplus + 1
                if k >= n:
                    break
                vmin = y[k] - 2.0 * lam
                vmax = y[k]
                umin = lam
                umax = -lam
            else:
                val = vmin + umin / (k - k0 + 1)
                while k0 <= k:
                    x[k0] = val
                    k0 += 1
                break
            continue

        yk1 = y[k + 1]
        if yk1 + umin < vmin - lam:
            while k0 <= kminus:
                x[k0] = vmin
                k0 += 1
            k = k0 = kminus = kplus = kminus + 1
            vmin = y[k]
            vmax = y[k] + 2.0 * lam
            umin = lam
            umax = -lam
        elif yk1 + umax > vmax + lam:
            while k0 <= kplus:
                x[k0] = vmax
                k0 += 1
            k = k0 = kminus = kplus = kplus + 1
            vmin = y[k] - 2.0 * lam
            vmax = y[k]
            umin = lam
            umax = -lam
        else:
            k += 1
            umin += y[k] - vmin
            umax += y[k] - vmax
            if umin >= lam:
                vmin += (umin - lam) / (k - k0 + 1)
                umin = lam
                kminus = k
            if umax <= -lam:
                vmax += (umax + lam) / (k - k0 + 1)
                umax = -lam
                kplus = k
    return x
