"""Discrete Fourier Transform algorithms: Iterative Radix-2 Cooley-Tukey, Bluestein Chirp-Z, Naive DFT, SciPy FFT."""
from __future__ import annotations

import math
import numpy as np
from scipy import fft as sp_fft


def naive_dft(x: np.ndarray) -> np.ndarray:
    """Exact O(N^2) matrix-vector DFT."""
    arr = np.asarray(x, dtype=np.complex128)
    n = arr.shape[0]
    if n == 0:
        raise ValueError("Input signal must be non-empty")
    k = np.arange(n, dtype=np.float64)[:, None]
    m = np.arange(n, dtype=np.float64)[None, :]
    W = np.exp(-2j * np.pi * k * m / n)
    return W @ arr


def cooley_tukey_radix2(x: np.ndarray) -> np.ndarray:
    """Iterative in-place bit-reversal radix-2 Cooley-Tukey FFT (requires N = 2^k)."""
    arr = np.asarray(x, dtype=np.complex128).copy()
    n = arr.shape[0]
    if n == 0 or (n & (n - 1)) != 0:
        raise ValueError("Cooley-Tukey radix-2 requires N to be a positive power of 2")
    if n == 1:
        return arr
    # Bit-reversal permutation
    bits = n.bit_length() - 1
    idx = np.arange(n, dtype=np.int64)
    rev = np.zeros(n, dtype=np.int64)
    for b in range(bits):
        rev = (rev << 1) | ((idx >> b) & 1)
    arr = arr[rev]
    # Iterative butterfly stages (vectorized per stage)
    size = 2
    while size <= n:
        half = size // 2
        twiddle = np.exp(-2j * np.pi * np.arange(half) / size)
        reshaped = arr.reshape(-1, size)
        even = reshaped[:, :half].copy()
        odd = reshaped[:, half:] * twiddle
        reshaped[:, :half] = even + odd
        reshaped[:, half:] = even - odd
        size <<= 1
    return arr


def cooley_tukey_iradix2(X: np.ndarray) -> np.ndarray:
    """Inverse radix-2 FFT via conjugate trick."""
    arr = np.asarray(X, dtype=np.complex128)
    return np.conj(cooley_tukey_radix2(np.conj(arr))) / arr.shape[0]


def bluestein_fft(x: np.ndarray) -> np.ndarray:
    """Arbitrary-length O(N log N) Chirp-Z (Bluestein) FFT using our radix-2 Cooley-Tukey engine."""
    arr = np.asarray(x, dtype=np.complex128)
    n = arr.shape[0]
    if n == 0:
        raise ValueError("Input signal must be non-empty")
    if n == 1:
        return arr.copy()
    # Next power of 2 >= 2*n - 1
    m = 1 << (2 * n - 2).bit_length()
    k = np.arange(n, dtype=np.float64)
    chirp = np.exp(-1j * np.pi * (k ** 2) / n)
    a = np.zeros(m, dtype=np.complex128)
    a[:n] = arr * chirp
    b = np.zeros(m, dtype=np.complex128)
    b[:n] = np.conj(chirp)
    b[m - n + 1:] = np.conj(chirp[1:][::-1])
    conv = cooley_tukey_iradix2(cooley_tukey_radix2(a) * cooley_tukey_radix2(b))
    return conv[:n] * chirp


def bluestein_ifft(X: np.ndarray) -> np.ndarray:
    arr = np.asarray(X, dtype=np.complex128)
    return np.conj(bluestein_fft(np.conj(arr))) / arr.shape[0]


def scipy_pocketfft(x: np.ndarray) -> np.ndarray:
    return np.asarray(sp_fft.fft(np.asarray(x, dtype=np.complex128)), dtype=np.complex128)


def parseval_rel_error(x: np.ndarray, X: np.ndarray) -> float:
    e_time = float(np.sum(np.abs(x) ** 2))
    e_freq = float(np.sum(np.abs(X) ** 2) / x.shape[0])
    return abs(e_time - e_freq) / max(e_time, 1e-15)
