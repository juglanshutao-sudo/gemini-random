import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from decoding_sim import SyntheticLanguageModel, decode_sequence, filter_min_p, filter_top_k, filter_top_p, sequence_metrics, softmax


def test_v2_guards_and_full_prefix_contrastive():
    lm = SyntheticLanguageModel(vocab_size=64, seed=42)
    for bad in (
        lambda: decode_sequence(lm, "contrastive", top_k=0),
        lambda: decode_sequence(lm, "contrastive", alpha=1.5),
    ):
        try:
            bad()
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass
    g_seq, _ = decode_sequence(lm, "greedy", max_len=48, seed=0)
    c_seq, _ = decode_sequence(lm, "contrastive", max_len=48, seed=0, alpha=0.6)
    assert sequence_metrics(c_seq)["rep_3"] < sequence_metrics(g_seq)["rep_3"]
