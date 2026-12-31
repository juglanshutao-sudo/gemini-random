import math
import numpy as np


def quasicrystal_field(size: int = 128, symmetry: int = 5, freq: float = 6.0, phase: float = 0.0) -> np.ndarray:
    """Sum of plane waves at evenly spaced angles k*pi/symmetry (aperiodic for 5, 7, 8, 10, 12)."""
    if size < 8 or symmetry < 2:
        raise ValueError("size must be >= 8 and symmetry >= 2")
    lin = np.linspace(-math.pi, math.pi, size)
    X, Y = np.meshgrid(lin, lin)
    angles = np.arange(symmetry) * (math.pi / symmetry)
    field = np.zeros_like(X)
    for th in angles:
        field += np.cos(freq * (X * math.cos(th) + Y * math.sin(th)) + phase)
    return field / symmetry


def moire_bilayer_field(size: int = 128, twist_deg: float = 5.0, freq: float = 10.0) -> np.ndarray:
    """Interference of two hexagonal 3-wave lattices twisted by twist_deg."""
    lin = np.linspace(-math.pi, math.pi, size)
    X, Y = np.meshgrid(lin, lin)
    th0 = np.array([0.0, math.pi / 3.0, 2.0 * math.pi / 3.0])
    twist = math.radians(twist_deg)
    f1 = sum(np.cos(freq * (X * math.cos(t) + Y * math.sin(t))) for t in th0) / 3.0
    f2 = sum(np.cos(freq * (X * math.cos(t + twist) + Y * math.sin(t + twist))) for t in th0) / 3.0
    return 0.5 * (f1 + f2)


def moire_superlattice_period(a: float, twist_deg: float) -> float:
    """Exact Moiré wavelength L = a / (2 * sin(theta / 2))."""
    rad = abs(math.radians(twist_deg))
    if rad < 1e-9:
        return float("inf")
    return a / (2.0 * math.sin(0.5 * rad))
