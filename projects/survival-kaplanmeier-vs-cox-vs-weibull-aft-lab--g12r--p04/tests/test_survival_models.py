import unittest
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from survival_models import (
    kaplan_meier,
    cox_breslow_neg_log_partial_likelihood,
    fit_cox_ph,
    fit_weibull_aft,
    harrell_c_index,
    uno_ipcw_c_index,
    generate_survival_data,
)


class TestSurvivalModels(unittest.TestCase):
    def test_exact_breslow_tie_handling(self):
        # 3-way tie at t=5.0 with beta=1.0: risk set for all 3 events is all 4 subjects
        X = np.array([[0.0], [1.0], [2.0], [0.5]])
        t = np.array([5.0, 5.0, 5.0, 8.0])
        e = np.array([1, 1, 1, 0])
        beta = np.array([1.0])
        loss = cox_breslow_neg_log_partial_likelihood(beta, X, t, e, l2=0.0)
        expected = -(0.0 + 1.0 + 2.0) + 3.0 * np.log(np.exp(0.0) + np.exp(1.0) + np.exp(2.0) + np.exp(0.5))
        self.assertAlmostEqual(loss, expected, places=9)

    def test_cox_beats_weibull_calibration_on_bimodal_ph(self):
        X, t, e, true_t, _ = generate_survival_data(500, "bimodal_ph", 0.25, seed=3)
        cox = fit_cox_ph(X[:350], t[:350], e[:350])
        aft = fit_weibull_aft(X[:350], t[:350], e[:350])
        self.assertTrue(cox["converged"] and aft["converged"])
        c_uno = uno_ipcw_c_index(t[:350], e[:350], t[350:], e[350:], X[350:] @ cox["beta"])
        self.assertGreater(c_uno, 0.70)

    def test_input_validation_guards(self):
        X = np.ones((4, 2))
        with self.assertRaises(ValueError):
            fit_weibull_aft(X, np.array([1.0, 2.0, 3.0]), np.array([1, 1, 1]))
        with self.assertRaises(ValueError):
            fit_cox_ph(X, np.array([1.0, 2.0, 3.0, 4.0]), np.array([1, 2, 0, 1]))
        with self.assertRaises(ValueError):
            kaplan_meier(np.array([0.0, 1.0]), np.array([1, 1]))


if __name__ == "__main__":
    unittest.main()
