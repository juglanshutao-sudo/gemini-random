"""Time-frequency transforms: Windowed FFT, STFT, and Analytic Morlet CWT."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def compute_windowed_fft(x: np.ndarray, fs: float) -> Tuple[np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=float)
    n = len(x)
    win = np.hanning(n)
    spec = np.abs(np.fft.rfft(x * win)) / (np.sum(win) / 2.0)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    return freqs, spec


def compute_stft(x: np.ndarray, fs: float, nperseg: int = 128, hop: int = 16) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=float)
    n = len(x)
    if nperseg > n or hop < 1:
        raise ValueError("invalid nperseg or hop")
    win = np.hanning(nperseg)
    norm = np.sum(win) / 2.0
    starts = np.arange(0, n - nperseg + 1, hop)
    frames = np.lib.stride_tricks.sliding_window_view(x, nperseg)[starts]
    mag = np.abs(np.fft.rfft(frames * win, axis=1)).T / norm
    freqs = np.fft.rfftfreq(nperseg, d=1.0 / fs)
    times = (starts + nperseg / 2.0) / fs
    return times, freqs, mag


def compute_morlet_cwt(x: np.ndarray, fs: float, freqs: np.ndarray, w0: float = 6.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """FFT-accelerated analytic Morlet Continuous Wavelet Transform."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    freqs = np.asarray(freqs, dtype=float)
    if np.any(freqs <= 0):
        raise ValueError("frequencies must be positive")
    X_f = np.fft.fft(x)
    omega = 2.0 * np.pi * np.fft.fftfreq(n, d=1.0 / fs)
    cwt = np.zeros((len(freqs), n), dtype=float)
    for i, f0 in enumerate(freqs):
        scale = w0 / (2.0 * np.pi * f0)
        # Analytic Morlet in frequency domain (zero for negative freqs)
        psi_hat = np.where(omega > 0.0, np.exp(-0.5 * (scale * omega - w0) ** 2), 0.0)
        # Normalize peak response to unit amplitude
        psi_hat = psi_hat / (np.max(psi_hat) + 1e-12)
        cwt[i] = np.abs(np.fft.ifft(X_f * psi_hat)) * 2.0
    times = np.arange(n) / fs
    return times, freqs, cwt


def track_ridge_freq(tfr: np.ndarray, freqs: np.ndarray) -> np.ndarray:
    idx = np.argmax(tfr, axis=0)
    return freqs[idx]
