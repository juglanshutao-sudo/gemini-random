import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ts_forecasters import (
    forecast_seasonal_naive,
    forecast_ar_ols,
    forecast_holt_winters_additive,
    forecast_kalman_local_trend,
    mase,
    generate_ts_regime,
)


class TestTSForecasters(unittest.TestCase):
    def test_holt_winters_beats_naive_on_additive_seasonal(self):
        y = generate_ts_regime("additive_seasonal", n_total=144, period=12, seed=42)
        y_tr, y_te = y[:120], y[120:]
        m_hw = mase(y_tr, y_te, forecast_holt_winters_additive(y_tr, 24, 12), 12)
        m_nv = mase(y_tr, y_te, forecast_seasonal_naive(y_tr, 24, 12), 12)
        self.assertLess(m_hw, m_nv * 0.5)

    def test_kalman_and_ar_beat_naive_on_linear_trend(self):
        y = generate_ts_regime("linear_trend", n_total=144, period=12, seed=43)
        y_tr, y_te = y[:120], y[120:]
        m_kf = mase(y_tr, y_te, forecast_kalman_local_trend(y_tr, 24), 12)
        m_ar = mase(y_tr, y_te, forecast_ar_ols(y_tr, 24, p=12), 12)
        m_nv = mase(y_tr, y_te, forecast_seasonal_naive(y_tr, 24, 12), 12)
        self.assertLess(m_kf, m_nv * 0.4)
        self.assertLess(m_ar, m_nv * 0.5)


if __name__ == "__main__":
    unittest.main()
