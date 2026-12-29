import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from rl_agents import argmax_random, run_cliffwalk, run_maxbias


def test_random_tie_breaking_is_unbiased():
    rng = np.random.default_rng(0)
    picks = [argmax_random(np.zeros(4), rng) for _ in range(200)]
    assert len(set(picks)) == 4


def test_expected_sarsa_safer_online_while_qlearning_greedy_optimal():
    q_res = [run_cliffwalk("Q-Learning", episodes=400, seed=s) for s in range(5)]
    es_res = [run_cliffwalk("Expected-SARSA", episodes=400, seed=s) for s in range(5)]
    assert np.mean([np.mean(r["returns"][-100:]) for r in es_res]) > np.mean([np.mean(r["returns"][-100:]) for r in q_res]) + 10.0
    assert np.mean([r["greedy_return"] for r in q_res]) >= -15.0


def test_double_q_reduces_maximization_bias():
    q_left = [np.mean(run_maxbias("Q-Learning", episodes=200, seed=s)["left_choices"][:100]) for s in range(10)]
    dq_left = [np.mean(run_maxbias("Double-Q", episodes=200, seed=s)["left_choices"][:100]) for s in range(10)]
    assert np.mean(dq_left) < np.mean(q_left) - 0.15
