import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from pruning_methods import (
    evaluate_pruned,
    generate_layer_problem,
    prune_magnitude,
    prune_sparsegpt,
    prune_wanda,
)


def test_exact_2_4_structure_and_sparsity():
    W, X_cal, _ = generate_layer_problem("isotropic", n_cal=256, n_eval=64, d_in=64, d_out=32, seed=0)
    for fn in (
        lambda: prune_magnitude(W, 0.5, "2:4"),
        lambda: prune_wanda(W, X_cal, 0.5, "2:4"),
        lambda: prune_sparsegpt(W, X_cal, 0.5, "2:4"),
    ):
        W_hat = fn()
        blocks = (W_hat == 0.0).reshape(32, 16, 4)
        assert np.all(blocks.sum(axis=2) == 2)


def test_wanda_and_sparsegpt_beat_magnitude_on_outliers():
    W, X_cal, X_eval = generate_layer_problem("outlier_channels", seed=1)
    mse_mag = evaluate_pruned(W, prune_magnitude(W, 0.5, "unstructured"), X_eval)["mse"]
    mse_wan = evaluate_pruned(W, prune_wanda(W, X_cal, 0.5, "unstructured"), X_eval)["mse"]
    mse_sgpt = evaluate_pruned(W, prune_sparsegpt(W, X_cal, 0.5, "unstructured"), X_eval)["mse"]
    assert mse_wan < mse_mag * 0.3
    assert mse_sgpt < mse_mag * 0.3


def test_sparsegpt_beats_wanda_on_correlated_outliers():
    W, X_cal, X_eval = generate_layer_problem("correlated_outliers", seed=2)
    mse_wan = evaluate_pruned(W, prune_wanda(W, X_cal, 0.5, "unstructured"), X_eval)["mse"]
    mse_sgpt = evaluate_pruned(W, prune_sparsegpt(W, X_cal, 0.5, "unstructured"), X_eval)["mse"]
    assert mse_sgpt < mse_wan * 0.65
