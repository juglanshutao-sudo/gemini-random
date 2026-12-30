import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from calibration import (
    sigmoid, binary_nll, expected_calibration_error, adaptive_ece,
    fit_temperature, fit_platt, fit_isotonic_pava, predict_isotonic, generate_split_data,
)


def test_pava_ties_monotone_and_bounded_nll():
    # Tied scores must aggregate cleanly without order-dependent duplicates
    s = np.array([0.2, 0.2, 0.5, 0.8, 0.8])
    y = np.array([0.0, 1.0, 0.0, 1.0, 1.0])
    kx, ky = fit_isotonic_pava(s, y, laplace_alpha=0.5)
    assert np.all(np.diff(ky) >= -1e-12)
    assert np.all((ky > 0.0) & (ky < 1.0))  # Laplace prevents 0/1 NLL blowup


def test_platt_and_laplace_pava_on_shifted_bias():
    lc, yc, lt, yt = generate_split_data("shifted_bias", n_cal=500, n_test=2000, cal_seed=1, test_seed=99)
    T = fit_temperature(lc, yc)
    a, b = fit_platt(lc, yc)
    kx, ky = fit_isotonic_pava(sigmoid(lc), yc, laplace_alpha=0.5)
    p_iso = predict_isotonic(kx, ky, sigmoid(lt))
    assert expected_calibration_error(sigmoid(a * lt + b), yt) < expected_calibration_error(sigmoid(lt / T), yt)
    assert binary_nll(p_iso, yt) < binary_nll(sigmoid(lt), yt)  # No NLL blowup!
    assert adaptive_ece(sigmoid(a * lt + b), yt) < 0.05


def test_empty_input_guard():
    try:
        expected_calibration_error(np.array([]), np.array([]))
        assert False
    except ValueError:
        pass
