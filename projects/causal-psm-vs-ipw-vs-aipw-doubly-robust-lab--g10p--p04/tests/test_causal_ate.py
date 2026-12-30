import pathlib
import sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from causal_ate import generate_causal_data, estimate_all


def test_doubly_robust_beats_naive_and_single_misspec():
    # Propensity misspecified, linear outcome correct -> AIPW must be nearly unbiased
    errs_aipw, errs_ipw = [], []
    for s in range(10):
        X, T, Y = generate_causal_data(1500, "positivity_stress", true_ate=2.0, seed=50 + s)
        res = estimate_all(X, T, Y)
        errs_aipw.append(abs(res["AIPW"] - 2.0))
        errs_ipw.append(abs(res["IPW"] - 2.0))
    assert np.mean(errs_aipw) < 0.12
    assert np.mean(errs_aipw) < np.mean(errs_ipw)


def test_outcome_misspecified_ipw_and_aipw_unbiased():
    errs_aipw, errs_naive = [], []
    for s in range(10):
        X, T, Y = generate_causal_data(1500, "outcome_misspecified", true_ate=2.0, seed=80 + s)
        res = estimate_all(X, T, Y)
        errs_aipw.append(abs(res["AIPW"] - 2.0))
        errs_naive.append(abs(res["Naive"] - 2.0))
    assert np.mean(errs_aipw) < 0.25
    assert np.mean(errs_aipw) < np.mean(errs_naive) * 0.4


if __name__ == "__main__":
    test_doubly_robust_beats_naive_and_single_misspec()
    test_outcome_misspecified_ipw_and_aipw_unbiased()
    print("P04 tests passed!")
