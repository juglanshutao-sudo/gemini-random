import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from calibration import (
    sigmoid, expected_calibration_error, fit_temperature, fit_platt,
    fit_isotonic_pava, predict_isotonic, generate_calibration_data,
)


def test_pava_monotone_and_bounded():
    rng = np.random.default_rng(42)
    s = rng.random(200)
    y = (rng.random(200) < s).astype(float)
    kx, ky = fit_isotonic_pava(s, y)
    assert np.all(np.diff(ky) >= -1e-12)
    assert np.all((ky >= 0.0) & (ky <= 1.0))


def test_platt_beats_temp_on_shifted_bias():
    lc, yc, lt, yt = generate_calibration_data("shifted_bias", n_cal=600, n_test=2000, seed=1)
    T = fit_temperature(lc, yc)
    a, b = fit_platt(lc, yc)
    ece_uncal = expected_calibration_error(sigmoid(lt), yt)
    ece_temp = expected_calibration_error(sigmoid(lt / T), yt)
    ece_platt = expected_calibration_error(sigmoid(a * lt + b), yt)
    assert ece_platt < ece_temp < ece_uncal
