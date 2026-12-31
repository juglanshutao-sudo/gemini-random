"""1D Linear Convolution 4-Method Engine (V2: strict block_size validation)."""
from __future__ import annotations
import numpy as np


def _next_pow2(n: int) -> int:
    return 1 << (max(1, int(n)) - 1).bit_length()


def _validate_inputs(x: np.ndarray, h: np.ndarray):
    x = np.asarray(x, dtype=np.float64)
    h = np.asarray(h, dtype=np.float64)
    if x.ndim != 1 or h.ndim != 1 or x.size == 0 or h.size == 0:
        raise ValueError("Inputs must be non-empty 1D arrays")
    return x, h


def conv_direct(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    x, h = _validate_inputs(x, h)
    return np.convolve(x, h, mode="full")


def conv_fft(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    x, h = _validate_inputs(x, h)
    out_len = x.size + h.size - 1
    nfft = _next_pow2(out_len)
    return np.fft.irfft(np.fft.rfft(x, n=nfft) * np.fft.rfft(h, n=nfft), n=nfft)[:out_len]


def conv_overlap_add(x: np.ndarray, h: np.ndarray, block_size: int | None = None) -> np.ndarray:
    x, h = _validate_inputs(x, h)
    if block_size is not None and int(block_size) < 1:
        raise ValueError("block_size must be >= 1")
    N, M = x.size, h.size
    out_len = N + M - 1
    if block_size is None:
        nfft = _next_pow2(max(4 * M, 64))
        L = nfft - M + 1
    else:
        L = int(block_size)
        nfft = _next_pow2(L + M - 1)
    H = np.fft.rfft(h, n=nfft)
    y = np.zeros(out_len, dtype=np.float64)
    for start in range(0, N, L):
        chunk = x[start : start + L]
        seg = np.fft.irfft(np.fft.rfft(chunk, n=nfft) * H, n=nfft)[: chunk.size + M - 1]
        y[start : start + seg.size] += seg
    return y


def conv_overlap_save(x: np.ndarray, h: np.ndarray, block_size: int | None = None) -> np.ndarray:
    x, h = _validate_inputs(x, h)
    if block_size is not None and int(block_size) < 1:
        raise ValueError("block_size must be >= 1")
    N, M = x.size, h.size
    out_len = N + M - 1
    if block_size is None:
        nfft = _next_pow2(max(4 * M, 64))
    else:
        nfft = _next_pow2(max(int(block_size) + M - 1, M))
    step = nfft - (M - 1)
    H = np.fft.rfft(h, n=nfft)
    padded = np.zeros(M - 1 + out_len + step, dtype=np.float64)
    padded[M - 1 : M - 1 + N] = x
    y = np.empty(out_len, dtype=np.float64)
    pos = out_pos = 0
    while out_pos < out_len:
        frame = padded[pos : pos + nfft]
        circ = np.fft.irfft(np.fft.rfft(frame, n=nfft) * H, n=nfft)
        valid = circ[M - 1 :]
        take = min(step, out_len - out_pos)
        y[out_pos : out_pos + take] = valid[:take]
        pos += step
        out_pos += take
    return y


ENGINES = {
    "Direct Time-Domain": conv_direct,
    "Single-Shot FFT": conv_fft,
    "Overlap-Add (OLA)": conv_overlap_add,
    "Overlap-Save (OLS)": conv_overlap_save,
}
