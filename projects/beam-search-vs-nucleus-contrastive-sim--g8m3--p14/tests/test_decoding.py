import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from decoding_sim import SyntheticLanguageModel, decode_sequence, filter_min_p, filter_top_k, filter_top_p, sequence_metrics, softmax


def test_probability_mass_conservation():
    p = softmax(np.array([3.0, 2.0, 1.0, 0.0, -1.0]))
    for pf in (filter_top_k(p, 3), filter_top_p(p, 0.8), filter_min_p(p, 0.2)):
        assert abs(float(np.sum(pf)) - 1.0) < 1e-12
        assert np.all(pf >= 0.0)


def test_contrastive_and_sampling_break_greedy_repetition_loop():
    lm = SyntheticLanguageModel(vocab_size=64, seed=42)
    g_seq, _ = decode_sequence(lm, "greedy", max_len=48, seed=0)
    c_seq, _ = decode_sequence(lm, "contrastive", max_len=48, seed=0, alpha=0.6)
    p_seq, _ = decode_sequence(lm, "top_p", max_len=48, seed=0, top_p=0.85)
    assert sequence_metrics(c_seq)["rep_3"] < sequence_metrics(g_seq)["rep_3"]
    assert sequence_metrics(p_seq)["distinct_2"] > sequence_metrics(g_seq)["distinct_2"]
