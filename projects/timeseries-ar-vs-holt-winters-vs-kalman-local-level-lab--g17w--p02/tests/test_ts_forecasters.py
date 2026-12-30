import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ts_forecasters import (
    forecast_ar_ols,
    forecast_holt_winters_additive,
    forecast_kalman_local_trend,
    forecast_seasonal_naive,
    make_ts_regime,
    mase,
)


class TestTSForecastersV2(unittest.TestCase):
    def test_holt_winters_zero_error_on_exact_linear_trend(self):
        y = 10.0 + np.arange(48, dtype=np.float64)
        pred = forecast_holt_winters_additive(y[:36], 12, period=12, alpha=0.3, beta=0.1, gamma=0.2)
        self.assertLess(float(np.max(np.abs(pred - y[36:]))), 1e-6)

    def test_holt_winters_beats_naive_on_additive_seasonal(self):
        y = make_ts_regime(144, "additive_seasonal", seed=5)
        p_hw = forecast_holt_winters_additive(y[:120], 24)
        p_sn = forecast_seasonal_naive(y[:120], 24)
        self.assertLess(mase(y[:120], y[120:], p_hw), mase(y[:120], y[120:], p_sn))

    def test_kalman_joseph_covariance_is_symmetric_and_psd(self):
        y = 10.0 + 0.5 * np.arange(80, dtype=np.float64)
        _, P = forecast_kalman_local_trend(y, 5, r_obs=1e-12, return_cov=True)
        self.assertAlmostEqual(float(P[0, 1]), float(P[1, 0]), places=15)
        eigvals = np.linalg.eigvalsh(P)
        self.assertGreaterEqual(float(np.min(eigvals)), -1e-15)

    def test_edge_cases_n1_and_empty(self):
        p1 = forecast_ar_ols(np.array([42.0]), horizon=3)
        self.assertTrue(np.allclose(p1, [42.0, 42.0, 42.0]))
        with self.assertRaises(ValueError):
            forecast_seasonal_naive(np.array([]), horizon=3)


if __name__ == "__main__":
    unittest.main()
