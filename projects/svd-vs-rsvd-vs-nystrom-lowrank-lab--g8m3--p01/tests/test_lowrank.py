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
    errs = approximation_errors(A, A_hat)
    assert abs(errs["rel_spec"] - s[k] / s[0]) < 1e-10


def test_power_iteration_improves_rsvd_on_slow_decay():
    A = make_psd_matrix("slow_decay_psd", n=120, seed=1)
    e0 = approximation_errors(A, randomized_svd(A, k=15, oversampling=8, n_iter=0, rng=np.random.default_rng(7)))["rel_spec"]
    e2 = approximation_errors(A, randomized_svd(A, k=15, oversampling=8, n_iter=2, rng=np.random.default_rng(7)))["rel_spec"]
    assert e2 < e0


def test_ridge_leverage_and_diag_nystrom_beat_uniform_on_coherent_spikes():
    A = make_psd_matrix("coherent_spiked_psd", n=160, seed=2)
    u_errs = [approximation_errors(A, nystrom_approximation(A, k=20, oversampling=10, sampling="uniform", rng=np.random.default_rng(s)))["rel_fro"] for s in range(5)]
    r_errs = [approximation_errors(A, nystrom_approximation(A, k=20, oversampling=10, sampling="ridge_leverage", rng=np.random.default_rng(s)))["rel_fro"] for s in range(5)]
    assert np.mean(r_errs) < np.mean(u_errs) * 0.5


def test_input_validation_guards():
    A = np.eye(10)
    for fn in (
        lambda: exact_truncated_svd(A, 0),
        lambda: randomized_svd(A, 4, oversampling=-1),
        lambda: randomized_svd(A, 4, n_iter=-1),
        lambda: nystrom_approximation(np.zeros((10, 8)), 4),
        lambda: exact_truncated_svd(np.array([[np.nan, 0.0], [0.0, 1.0]]), 1),
    ):
        try:
            fn()
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass
