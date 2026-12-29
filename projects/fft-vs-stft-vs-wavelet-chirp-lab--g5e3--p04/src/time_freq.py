"""Time-frequency transforms (V2): Windowed FFT, STFT, and Reflect-Padded Analytic Morlet CWT."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def compute_windowed_fft(x: np.ndarray, fs: float) -> Tuple[np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or len(x) < 2 or fs <= 0:
        raise ValueError("x must be 1D with len >= 2 and fs > 0")
    n = len(x)
    win = np.hanning(n)
    spec = np.abs(np.fft.rfft(x * win)) / (np.sum(win) / 2.0)
    spec[0] /= 2.0
    if n % 2 == 0:
        spec[-1] /= 2.0
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    return freqs, spec


def compute_stft(x: np.ndarray, fs: float, nperseg: int = 128, hop: int = 16) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or len(x) < 2 or fs <= 0 or nperseg < 2 or nperseg > len(x) or hop < 1:
        raise ValueError("invalid STFT parameters")
    n = len(x)
    win = np.hanning(nperseg)
    norm = np.sum(win) / 2.0
    starts = np.arange(0, n - nperseg + 1, hop)
    frames = np.lib.stride_tricks.sliding_window_view(x, nperseg)[starts]
    mag = np.abs(np.fft.rfft(frames * win, axis=1)).T / norm
    mag[0] /= 2.0
    if nperseg % 2 == 0:
        mag[-1] /= 2.0
    freqs = np.fft.rfftfreq(nperseg, d=1.0 / fs)
    # Exact symmetric Hann center is (nperseg - 1) / 2.0
    times = (starts + (nperseg - 1) / 2.0) / fs
    return times, freqs, mag


def compute_morlet_cwt(x: np.ndarray, fs: float, freqs: np.ndarray, w0: float = 6.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Reflect-padded FFT-accelerated analytic Morlet CWT."""
    x = np.asarray(x, dtype=float)
    freqs = np.asarray(freqs, dtype=float)
    if x.ndim != 1 or len(x) < 2 or fs <= 0 or w0 <= 0:
        raise ValueError("invalid CWT parameters")
    if np.any(freqs <= 0) or np.any(freqs >= fs / 2.0):
        raise ValueError("frequencies must satisfy 0 < f < fs/2")
    n = len(x)
    pad = min(n - 1, 256)
    x_pad = np.pad(x, (pad, pad), mode="reflect")
    m = len(x_pad)
    X_f = np.fft.fft(x_pad)
    omega = 2.0 * np.pi * np.fft.fftfreq(m, d=1.0 / fs)
    cwt = np.zeros((len(freqs), n), dtype=float)
    for i, f0 in enumerate(freqs):
        scale = w0 / (2.0 * np.pi * f0)
        psi_hat = np.where(omega > 0.0, np.exp(-0.5 * (scale * omega - w0) ** 2), 0.0)
        psi_hat = psi_hat / (np.max(psi_hat) + 1e-12)
        full = np.abs(np.fft.ifft(X_f * psi_hat)) * 2.0
        cwt[i] = full[pad : pad + n]
    times = np.arange(n) / fs
    return times, freqs, cwt


def track_ridge_freq(tfr: np.ndarray, freqs: np.ndarray) -> np.ndarray:
    return freqs[np.argmax(tfr, axis=0)]
