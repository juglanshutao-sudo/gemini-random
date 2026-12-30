"""Nonparametric PSD Estimators (V2): Periodogram, Bartlett, Periodic-Hann Welch, and Sine Multitaper."""
import numpy as np


def _one_sided_psd(X_fft: np.ndarray, fs: float, norm_factor: float, nfft: int) -> np.ndarray:
    p = (np.abs(X_fft) ** 2) / (fs * norm_factor)
    if nfft % 2 == 0:
        p[1:-1] *= 2.0
    else:
        p[1:] *= 2.0
    return p


def psd_periodogram(x: np.ndarray, fs: float = 1024.0, nfft: int = None):
    x = np.asarray(x, dtype=float) - np.mean(x)
    n = len(x)
    nf = int(nfft) if nfft is not None else n
    freqs = np.fft.rfftfreq(nf, d=1.0 / fs)
    X = np.fft.rfft(x, n=nf)
    return freqs, _one_sided_psd(X, fs, float(n), nf)


def psd_bartlett(x: np.ndarray, fs: float = 1024.0, n_segments: int = 8, nfft: int = None):
    x = np.asarray(x, dtype=float) - np.mean(x)
    seg_len = max(1, len(x) // n_segments)
    nf = int(nfft) if nfft is not None else seg_len
    freqs = np.fft.rfftfreq(nf, d=1.0 / fs)
    acc = np.zeros_like(freqs)
    for i in range(n_segments):
        seg = x[i * seg_len : (i + 1) * seg_len]
        acc += _one_sided_psd(np.fft.rfft(seg, n=nf), fs, float(seg_len), nf)
    return freqs, acc / n_segments


def psd_welch(x: np.ndarray, fs: float = 1024.0, seg_len: int = 256, overlap: float = 0.5, nfft: int = None):
    x = np.asarray(x, dtype=float) - np.mean(x)
    if len(x) == 0:
        raise ValueError("Input signal must be non-empty.")
    seg_len = min(int(seg_len), len(x))
    step = max(1, int(seg_len * (1.0 - overlap)))
    win = np.hanning(seg_len + 1)[:-1]  # periodic Hann (sym=False)
    u = float(np.sum(win ** 2))
    nf = int(nfft) if nfft is not None else seg_len
    freqs = np.fft.rfftfreq(nf, d=1.0 / fs)
    acc = np.zeros_like(freqs)
    count = 0
    for start in range(0, len(x) - seg_len + 1, step):
        seg = x[start : start + seg_len] * win
        acc += _one_sided_psd(np.fft.rfft(seg, n=nf), fs, u, nf)
        count += 1
    return freqs, acc / max(count, 1)


def psd_multitaper_sine(x: np.ndarray, fs: float = 1024.0, k_tapers: int = 7, nfft: int = None):
    """Riedel-Sidorenko orthogonal sine multitaper PSD estimator on the full record."""
    x = np.asarray(x, dtype=float) - np.mean(x)
    n = len(x)
    nf = int(nfft) if nfft is not None else n
    freqs = np.fft.rfftfreq(nf, d=1.0 / fs)
    idx = np.arange(1, n + 1, dtype=float)
    acc = np.zeros_like(freqs)
    for k in range(1, k_tapers + 1):
        taper = np.sqrt(2.0 / (n + 1.0)) * np.sin(np.pi * k * idx / (n + 1.0))
        X = np.fft.rfft(x * taper, n=nf)
        acc += _one_sided_psd(X, fs, 1.0, nf)
    return freqs, acc / k_tapers
