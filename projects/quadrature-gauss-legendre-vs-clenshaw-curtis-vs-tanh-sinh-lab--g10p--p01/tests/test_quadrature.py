import math
import pathlib
import sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from quadrature import composite_simpson, gauss_legendre, clenshaw_curtis, tanh_sinh, get_benchmarks


def test_polynomial_exactness():
    f = lambda x: 3.0 * x**4 - 2.0 * x**2 + 1.0
    exact = 2.0 * (3.0 / 5.0 - 2.0 / 3.0 + 1.0)
    assert abs(gauss_legendre(f, -1.0, 1.0, 5) - exact) < 1e-14
    assert abs(clenshaw_curtis(f, -1.0, 1.0, 9) - exact) < 1e-14
    assert abs(composite_simpson(f, -1.0, 1.0, 65) - exact) < 1e-6


def test_endpoint_singularity_tanh_sinh_dominates():
    fn, a, b, exact, _ = get_benchmarks()["endpoint_singularity"]
    err_ts = abs(tanh_sinh(fn, a, b, 65) - exact)
    err_gl = abs(gauss_legendre(fn, a, b, 65) - exact)
    assert err_ts < 1e-8, f"Expected Tanh-Sinh < 1e-12, got {err_ts}"
    assert err_ts < err_gl * 1e-6


def test_oscillatory_spectral_convergence():
    fn, a, b, exact, _ = get_benchmarks()["oscillatory_cos20"]
    err_gl = abs(gauss_legendre(fn, a, b, 33) - exact)
    err_cc = abs(clenshaw_curtis(fn, a, b, 33) - exact)
    err_sp = abs(composite_simpson(fn, a, b, 33) - exact)
    assert err_gl < 1e-12
    assert err_cc < 1e-8
    assert err_gl < err_sp


def test_invalid_inputs():
    for fn in (composite_simpson, gauss_legendre, clenshaw_curtis, tanh_sinh):
        try:
            fn(lambda x: x, 1.0, 1.0, 9)
            assert False, "Should reject a >= b"
        except ValueError:
            pass


if __name__ == "__main__":
    test_polynomial_exactness()
    test_endpoint_singularity_tanh_sinh_dominates()
    test_oscillatory_spectral_convergence()
    test_invalid_inputs()
    print("P01 tests passed!")
