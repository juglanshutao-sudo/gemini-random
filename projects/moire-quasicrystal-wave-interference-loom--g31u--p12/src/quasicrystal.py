import math
import numpy as np


def quasicrystal_field(size: int = 128, symmetry: int = 5, freq: float = 6.0, phase: float = 0.0, twist_deg: float = 0.0) -> np.ndarray:
    """V2 fix (R5 #7): odd symmetry uses 2*pi*k/N wavevectors; even symmetry uses pi*k/N."""
    if size < 8:
        raise ValueError("size must be >= 8")
    if symmetry < 3:
        raise ValueError("symmetry must be >= 3")
    lin = np.linspace(-math.pi, math.pi, size)
    X, Y = np.meshgrid(lin, lin)
    theta0 = math.radians(twist_deg)
    field = np.zeros_like(X)
    step = (2.0 * math.pi / symmetry) if (symmetry % 2 == 1) else (math.pi / symmetry)
    for k in range(symmetry):
        ang = theta0 + k * step
        field += np.cos(freq * (X * math.cos(ang) + Y * math.sin(ang)) + phase)
    return field / float(symmetry)


def moire_bilayer_field(size: int = 128, twist_deg: float = 7.5, freq: float = 6.0, symmetry: int = 3, phase: float = 0.0) -> np.ndarray:
    if size < 8:
        raise ValueError("size must be >= 8")
    if symmetry < 3:
        raise ValueError("symmetry must be >= 3")
    f1 = quasicrystal_field(size=size, symmetry=symmetry, freq=freq, phase=phase, twist_deg=0.0)
    f2 = quasicrystal_field(size=size, symmetry=symmetry, freq=freq, phase=phase, twist_deg=twist_deg)
    return 0.5 * (f1 + f2)
