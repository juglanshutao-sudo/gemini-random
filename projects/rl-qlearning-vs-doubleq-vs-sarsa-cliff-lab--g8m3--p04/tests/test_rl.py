import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from rl_agents import run_cliffwalk, run_maxbias


def test_expected_sarsa_safer_than_qlearning_on_cliffwalk():
    q_rets = [np.mean(run_cliffwalk("Q-Learning", episodes=400, seed=s)["returns"][-100:]) for s in range(5)]
    es_rets = [np.mean(run_cliffwalk("Expected-SARSA", episodes=400, seed=s)["returns"][-100:]) for s in range(5)]
    assert np.mean(es_rets) > np.mean(q_rets) + 10.0


def test_double_q_reduces_maximization_bias():
    q_left = [np.mean(run_maxbias("Q-Learning", episodes=200, seed=s)["left_choices"][:100]) for s in range(10)]
    dq_left = [np.mean(run_maxbias("Double-Q", episodes=200, seed=s)["left_choices"][:100]) for s in range(10)]
    assert np.mean(dq_left) < np.mean(q_left) - 0.15
