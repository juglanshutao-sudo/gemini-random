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


def test_endpoint_singularity_both_ends():
    # Lower endpoint x^(-1/2) on [0, 1]
    err_lo_65 = abs(tanh_sinh(lambda x: 1.0 / np.sqrt(x), 0.0, 1.0, 65) - 2.0)
    err_lo_129 = abs(tanh_sinh(lambda x: 1.0 / np.sqrt(x), 0.0, 1.0, 129) - 2.0)
    # Symmetric endpoints on [-1, 1]: (1+x)^(-1/2) vs (1-x)^(-1/2), exact = 2*sqrt(2)
    exact_sym = 2.0 * math.sqrt(2.0)
    err_left = abs(tanh_sinh(lambda x: 1.0 / np.sqrt(1.0 + x), -1.0, 1.0, 65) - exact_sym)
    err_right = abs(tanh_sinh(lambda x: 1.0 / np.sqrt(1.0 - x), -1.0, 1.0, 65) - exact_sym)
    assert err_lo_65 < 1e-12, f"Expected < 1e-12 at n=65, got {err_lo_65}"
    assert err_lo_129 <= err_lo_65 + 1e-14, f"Error grew with n: {err_lo_65} -> {err_lo_129}"
    assert abs(err_left - err_right) < 1e-13, f"Asymmetric endpoint error: left={err_left}, right={err_right}"
    # Closed rules honestly return inf on endpoint singularity
    assert math.isinf(composite_simpson(lambda x: 1.0 / np.sqrt(x), 0.0, 1.0, 65))
    assert math.isinf(clenshaw_curtis(lambda x: 1.0 / np.sqrt(x), 0.0, 1.0, 65))


def test_oscillatory_spectral_convergence():
    fn, a, b, exact, _ = get_benchmarks()["oscillatory_cos20"]
    assert abs(gauss_legendre(fn, a, b, 33) - exact) < 1e-12
    assert abs(clenshaw_curtis(fn, a, b, 33) - exact) < 1e-8


def test_invalid_inputs():
    for fn in (composite_simpson, gauss_legendre, clenshaw_curtis, tanh_sinh):
        for bad in ((1.0, 1.0, 9), (float("nan"), 1.0, 9), (0.0, 1.0, 2)):
            try:
                fn(lambda x: x, *bad)
                assert False, f"Should reject {bad}"
            except ValueError:
                pass


if __name__ == "__main__":
    test_polynomial_exactness()
    test_endpoint_singularity_both_ends()
    test_oscillatory_spectral_convergence()
    test_invalid_inputs()
    print("P01 V2 tests passed!")
