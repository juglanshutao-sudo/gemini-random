import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from survival_models import (
    kaplan_meier,
    fit_cox_ph,
    predict_cox_survival,
    fit_weibull_aft,
    predict_weibull_survival,
    harrell_c_index,
    make_survival_dataset,
)


class TestSurvivalModels(unittest.TestCase):
    def test_cox_and_weibull_high_c_index_on_ph(self):
        X, t, e, _ = make_survival_dataset("weibull_ph", n=300, censor_rate=0.25, seed=1)
        m_cox = fit_cox_ph(X[:200], t[:200], e[:200])
        m_weib = fit_weibull_aft(X[:200], t[:200], e[:200])
        c_cox = harrell_c_index(t[200:], e[200:], X[200:] @ m_cox["beta"])
        c_weib = harrell_c_index(t[200:], e[200:], -(X[200:] @ m_weib["beta"]))
        self.assertGreater(c_cox, 0.72)
        self.assertGreater(c_weib, 0.72)

    def test_survival_curves_monotone_in_unit_interval(self):
        X, t, e, _ = make_survival_dataset("weibull_ph", n=120, censor_rate=0.2, seed=2)
        kt, ks = kaplan_meier(t, e)
        self.assertTrue(np.all(np.diff(ks) <= 1e-12))
        self.assertTrue(np.all((ks >= 0.0) & (ks <= 1.0)))
        grid = np.linspace(0.5, 10.0, 20)
        sc = predict_cox_survival(fit_cox_ph(X, t, e), X[:5], grid)
        sw = predict_weibull_survival(fit_weibull_aft(X, t, e), X[:5], grid)
        self.assertTrue(np.all((sc >= 0.0) & (sc <= 1.0)))
        self.assertTrue(np.all((sw >= 0.0) & (sw <= 1.0)))

    def test_input_guards(self):
        with self.assertRaises(ValueError):
            kaplan_meier([0.0, 1.0], [1, 1])
        with self.assertRaises(ValueError):
            kaplan_meier([], [])


if __name__ == "__main__":
    unittest.main()
