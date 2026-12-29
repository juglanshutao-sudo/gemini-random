import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from lowrank_methods import (
    approximation_errors,
    exact_truncated_svd,
    make_psd_matrix,
    nystrom_approximation,
    randomized_svd,
)


def test_exact_svd_matches_eckart_young():
    A = make_psd_matrix("fast_decay_psd", n=60, seed=0)
    k = 10
    A_hat = exact_truncated_svd(A, k)
    s = np.linalg.svd(A, compute_uv=False)
    expected_spec = s[k] / s[0]
    errs = approximation_errors(A, A_hat)
    assert abs(errs["rel_spec"] - expected_spec) < 1e-10


def test_power_iteration_improves_rsvd_on_slow_decay():
    A = make_psd_matrix("slow_decay_psd", n=120, seed=1)
    rng0 = np.random.default_rng(7)
    rng2 = np.random.default_rng(7)
    e0 = approximation_errors(A, randomized_svd(A, k=15, oversampling=8, n_iter=0, rng=rng0))["rel_spec"]
    e2 = approximation_errors(A, randomized_svd(A, k=15, oversampling=8, n_iter=2, rng=rng2))["rel_spec"]
    assert e2 < e0


def test_leverage_nystrom_beats_uniform_on_coherent_spikes():
    A = make_psd_matrix("coherent_spiked_psd", n=200, seed=2)
    u_errs = [
        approximation_errors(A, nystrom_approximation(A, k=20, oversampling=10, sampling="uniform", rng=np.random.default_rng(s)))["rel_fro"]
        for s in range(5)
    ]
    l_errs = [
        approximation_errors(A, nystrom_approximation(A, k=20, oversampling=10, sampling="diag_leverage", rng=np.random.default_rng(s)))["rel_fro"]
        for s in range(5)
    ]
    assert np.mean(l_errs) < np.mean(u_errs) * 0.5


def test_invalid_rank_and_nonsquare_guards():
    A = np.eye(10)
    for fn in (lambda: exact_truncated_svd(A, 0), lambda: nystrom_approximation(np.zeros((10, 8)), 4)):
        try:
            fn()
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass
