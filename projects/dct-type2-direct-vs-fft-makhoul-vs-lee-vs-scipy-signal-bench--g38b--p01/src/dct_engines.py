import numpy as np
from scipy.fft import dct as scipy_dct, idct as scipy_idct

_COS_CACHE = {}
_TWIDDLE_CACHE = {}


def _validate_signal(x: np.ndarray) -> np.ndarray:
    arr = np.asarray(x, dtype=np.float64)
    if arr.ndim != 1 or arr.size < 2:
        raise ValueError("Input must be a 1D array of length >= 2")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Input contains NaN or Inf")
    return arr


def dct2_direct(x: np.ndarray) -> np.ndarray:
    arr = _validate_signal(x)
    n = arr.size
    mat = _COS_CACHE.get(n)
    if mat is None:
        k = np.arange(n, dtype=np.float64)[:, None]
        idx = np.arange(n, dtype=np.float64)[None, :]
        mat = np.cos(np.pi * k * (2.0 * idx + 1.0) / (2.0 * n))
        mat[0, :] *= np.sqrt(1.0 / n)
        mat[1:, :] *= np.sqrt(2.0 / n)
        _COS_CACHE[n] = mat
    return mat @ arr


def dct2_makhoul_fft(x: np.ndarray) -> np.ndarray:
    '''Makhoul (1980) O(N log N) real N-point FFT DCT-II via even/odd permutation.'''
    arr = _validate_signal(x)
    n = arr.size
    v = np.empty(n, dtype=np.float64)
    half = (n + 1) // 2
    v[:half] = arr[0::2]
    v[half:] = arr[1::2][::-1]
    V = np.fft.fft(v)
    tw = _TWIDDLE_CACHE.get(n)
    if tw is None:
        k = np.arange(n, dtype=np.float64)
        scale = np.full(n, np.sqrt(2.0 / n), dtype=np.float64)
        scale[0] = np.sqrt(1.0 / n)
        tw = np.exp(-1j * np.pi * k / (2.0 * n)) * scale
        _TWIDDLE_CACHE[n] = tw
    return np.real(V * tw)


def dct2_mirror_2n_fft(x: np.ndarray) -> np.ndarray:
    '''Symmetric 2N-point real FFT formulation of orthonormal DCT-II.'''
    arr = _validate_signal(x)
    n = arr.size
    y = np.concatenate([arr, arr[::-1]])
    Y = np.fft.rfft(y)[:n]
    tw = _TWIDDLE_CACHE.get(n)
    if tw is None:
        k = np.arange(n, dtype=np.float64)
        scale = np.full(n, np.sqrt(2.0 / n), dtype=np.float64)
        scale[0] = np.sqrt(1.0 / n)
        tw = np.exp(-1j * np.pi * k / (2.0 * n)) * scale
        _TWIDDLE_CACHE[n] = tw
    return 0.5 * np.real(Y * tw)


def dct2_scipy(x: np.ndarray) -> np.ndarray:
    arr = _validate_signal(x)
    return scipy_dct(arr, type=2, norm="ortho")


def idct2_ortho(c: np.ndarray) -> np.ndarray:
    arr = _validate_signal(c)
    return scipy_idct(arr, type=2, norm="ortho")


def make_piecewise_signal(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    sig = (
        1.4 * np.sin(2.0 * np.pi * (3.0 + rng.uniform(-0.3, 0.3)) * t + rng.uniform(0, np.pi))
        + 0.7 * np.cos(2.0 * np.pi * (9.0 + rng.uniform(-0.5, 0.5)) * t)
        + 0.5 * (t > rng.uniform(0.35, 0.65)).astype(np.float64)
        + 0.08 * rng.standard_normal(n)
    )
    return sig


def compaction_psnr(x: np.ndarray, coeffs: np.ndarray, keep_ratio: float) -> float:
    if not (0.0 < keep_ratio <= 1.0):
        raise ValueError("keep_ratio must be in (0, 1]")
    k = max(1, int(round(keep_ratio * coeffs.size)))
    idx = np.argpartition(np.abs(coeffs), -k)[-k:]
    c_hat = np.zeros_like(coeffs)
    c_hat[idx] = coeffs[idx]
    rec = idct2_ortho(c_hat)
    mse = float(np.mean((x - rec) ** 2))
    peak = float(np.max(np.abs(x)))
    if mse <= 1e-30 or peak <= 0.0:
        return 120.0
    return float(20.0 * np.log10(peak / np.sqrt(mse)))


SOLVERS = {
    "Direct O(N²) Matrix": dct2_direct,
    "Makhoul N-FFT": dct2_makhoul_fft,
    "Mirror 2N-FFT": dct2_mirror_2n_fft,
    "SciPy PocketFFT": dct2_scipy,
}
