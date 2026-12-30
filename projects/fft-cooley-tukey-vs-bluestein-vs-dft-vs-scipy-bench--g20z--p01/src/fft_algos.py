"""Discrete Fourier Transform algorithms: Iterative Radix-2 Cooley-Tukey, Bluestein Chirp-Z, Naive DFT, SciPy FFT."""
from __future__ import annotations

import numpy as np
from scipy import fft as sp_fft


def _validate_1d(x: np.ndarray) -> np.ndarray:
    arr = np.asarray(x, dtype=np.complex128)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("Input signal must be a non-empty 1D array")
    return arr


def naive_dft(x: np.ndarray) -> np.ndarray:
    """Exact O(N^2) matrix-vector DFT with modular exponent reduction."""
    arr = _validate_1d(x)
    n = arr.shape[0]
    k = np.arange(n, dtype=np.int64)[:, None]
    m = np.arange(n, dtype=np.int64)[None, :]
    phase = ((k * m) % n).astype(np.float64)
    W = np.exp(-2j * np.pi * phase / n)
    return W @ arr


def cooley_tukey_radix2(x: np.ndarray) -> np.ndarray:
    """Iterative in-place bit-reversal radix-2 Cooley-Tukey FFT (requires N = 2^k)."""
    arr = _validate_1d(x).copy()
    n = arr.shape[0]
    if (n & (n - 1)) != 0:
        raise ValueError("Cooley-Tukey radix-2 requires N to be a positive power of 2")
    if n == 1:
        return arr
    bits = n.bit_length() - 1
    idx = np.arange(n, dtype=np.int64)
    rev = np.zeros(n, dtype=np.int64)
    for b in range(bits):
        rev = (rev << 1) | ((idx >> b) & 1)
    arr = arr[rev]
    size = 2
    while size <= n:
        half = size // 2
        twiddle = np.exp(-2j * np.pi * np.arange(half, dtype=np.float64) / size)
        reshaped = arr.reshape(-1, size)
        even = reshaped[:, :half].copy()
        odd = reshaped[:, half:] * twiddle
        reshaped[:, :half] = even + odd
        reshaped[:, half:] = even - odd
        size <<= 1
    return arr


def cooley_tukey_iradix2(X: np.ndarray) -> np.ndarray:
    """Inverse radix-2 FFT via conjugate trick."""
    arr = _validate_1d(X)
    return np.conj(cooley_tukey_radix2(np.conj(arr))) / arr.shape[0]


def bluestein_fft(x: np.ndarray) -> np.ndarray:
    """Arbitrary-length O(N log N) Chirp-Z (Bluestein) FFT with modular phase reduction (k^2 mod 2N)."""
    arr = _validate_1d(x)
    n = arr.shape[0]
    if n == 1:
        return arr.copy()
    m = 1 << (2 * n - 2).bit_length()
    k = np.arange(n, dtype=np.int64)
    phase = ((k * k) % (2 * n)).astype(np.float64)
    chirp = np.exp(-1j * np.pi * phase / n)
    a = np.zeros(m, dtype=np.complex128)
    a[:n] = arr * chirp
    b = np.zeros(m, dtype=np.complex128)
    b[:n] = np.conj(chirp)
    b[m - n + 1:] = np.conj(chirp[1:][::-1])
    conv = cooley_tukey_iradix2(cooley_tukey_radix2(a) * cooley_tukey_radix2(b))
    return conv[:n] * chirp


def bluestein_ifft(X: np.ndarray) -> np.ndarray:
    arr = _validate_1d(X)
    return np.conj(bluestein_fft(np.conj(arr))) / arr.shape[0]


def scipy_pocketfft(x: np.ndarray) -> np.ndarray:
    arr = _validate_1d(x)
    return np.asarray(sp_fft.fft(arr), dtype=np.complex128)


def parseval_rel_error(x: np.ndarray, X: np.ndarray) -> float:
    ax = _validate_1d(x)
    aX = _validate_1d(X)
    if ax.shape != aX.shape:
        raise ValueError("Time and frequency arrays must have identical 1D shapes")
    e_time = float(np.sum(np.abs(ax) ** 2))
    e_freq = float(np.sum(np.abs(aX) ** 2) / ax.shape[0])
    if e_time == 0.0:
        return 0.0 if e_freq == 0.0 else float("inf")
    return abs(e_time - e_freq) / e_time
