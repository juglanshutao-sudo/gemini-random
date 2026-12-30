import pathlib
import sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from causal_ate import generate_causal_data, estimate_all


def test_propensity_misspecified_aipw_beats_ipw():
    errs_aipw, errs_ipw = [], []
    for s in range(15):
        X, T, Y = generate_causal_data(1500, "propensity_misspecified", true_ate=2.0, seed=50 + s)
        res = estimate_all(X, T, Y)
        errs_aipw.append(abs(res["AIPW"] - 2.0))
        errs_ipw.append(abs(res["IPW"] - 2.0))
    assert np.mean(errs_aipw) < 0.12
    assert np.mean(errs_aipw) < np.mean(errs_ipw) * 0.5, f"AIPW={np.mean(errs_aipw)}, IPW={np.mean(errs_ipw)}"


def test_outcome_misspecified_ipw_and_aipw_unbiased():
    aipw_vals, naive_vals = [], []
    for s in range(15):
        X, T, Y = generate_causal_data(1500, "outcome_misspecified", true_ate=2.0, seed=80 + s)
        res = estimate_all(X, T, Y)
        aipw_vals.append(res["AIPW"])
        naive_vals.append(res["Naive"])
    assert abs(np.mean(aipw_vals) - 2.0) < 0.20
    assert abs(np.mean(aipw_vals) - 2.0) < abs(np.mean(naive_vals) - 2.0) * 0.25


def test_positivity_stress_and_input_guards():
    X, T, Y = generate_causal_data(1500, "positivity_stress", true_ate=2.0, seed=99)
    res = estimate_all(X, T, Y)
    assert abs(res["AIPW"] - 2.0) < abs(res["IPW"] - 2.0)
    # Non-binary T must raise ValueError
    T_bad = T.copy()
    T_bad[0] = 2.0
    try:
        estimate_all(X, T_bad, Y)
        assert False, "Should reject non-binary T"
    except ValueError:
        pass
    try:
        estimate_all(X, T, Y, clip=0.5)
        assert False, "Should reject clip >= 0.5"
    except ValueError:
        pass


if __name__ == "__main__":
    test_propensity_misspecified_aipw_beats_ipw()
    test_outcome_misspecified_ipw_and_aipw_unbiased()
    test_positivity_stress_and_input_guards()
    print("P04 V2 tests passed!")
