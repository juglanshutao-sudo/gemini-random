"""Nonparametric PSD Estimators: Periodogram, Bartlett, Welch, and Sine Multitaper (Riedel-Sidorenko)."""
import numpy as np


def _one_sided_psd(X_fft: np.ndarray, fs: float, norm_factor: float, nfft: int) -> np.ndarray:
    p = (np.abs(X_fft) ** 2) / (fs * norm_factor)
    if nfft % 2 == 0:
        p[1:-1] *= 2.0
    else:
        p[1:] *= 2.0
    return p


def psd_periodogram(x: np.ndarray, fs: float = 1024.0):
    x = np.asarray(x, dtype=float) - np.mean(x)
    n = len(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    X = np.fft.rfft(x)
    return freqs, _one_sided_psd(X, fs, float(n), n)


def psd_bartlett(x: np.ndarray, fs: float = 1024.0, n_segments: int = 8):
    x = np.asarray(x, dtype=float) - np.mean(x)
    seg_len = len(x) // n_segments
    freqs = np.fft.rfftfreq(seg_len, d=1.0 / fs)
    acc = np.zeros_like(freqs)
    for i in range(n_segments):
        seg = x[i * seg_len : (i + 1) * seg_len]
        acc += _one_sided_psd(np.fft.rfft(seg), fs, float(seg_len), seg_len)
    return freqs, acc / n_segments


def psd_welch(x: np.ndarray, fs: float = 1024.0, seg_len: int = 256, overlap: float = 0.5):
    x = np.asarray(x, dtype=float) - np.mean(x)
    step = max(1, int(seg_len * (1.0 - overlap)))
    win = np.hanning(seg_len)
    u = float(np.sum(win ** 2))
    freqs = np.fft.rfftfreq(seg_len, d=1.0 / fs)
    acc = np.zeros_like(freqs)
    count = 0
    for start in range(0, len(x) - seg_len + 1, step):
        seg = x[start : start + seg_len] * win
        acc += _one_sided_psd(np.fft.rfft(seg), fs, u, seg_len)
        count += 1
    return freqs, acc / max(count, 1)


def psd_multitaper_sine(x: np.ndarray, fs: float = 1024.0, k_tapers: int = 7):
    """Riedel-Sidorenko orthogonal sine multitaper PSD estimator on the full record."""
    x = np.asarray(x, dtype=float) - np.mean(x)
    n = len(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    idx = np.arange(1, n + 1, dtype=float)
    acc = np.zeros_like(freqs)
    for k in range(1, k_tapers + 1):
        taper = np.sqrt(2.0 / (n + 1.0)) * np.sin(np.pi * k * idx / (n + 1.0))
        # sum(taper^2) == 1.0 exactly
        X = np.fft.rfft(x * taper)
        acc += _one_sided_psd(X, fs, 1.0, n)
    return freqs, acc / k_tapers
