import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from pos_encodings import evaluate_extrapolation, yarn_ntk_inv_freq, rope_inv_freq


def test_extrapolation_ordering_at_512():
    sin_r = evaluate_extrapolation("Sinusoidal", seq_len=512, seed=0)
    yarn_r = evaluate_extrapolation("YaRN-NTK", seq_len=512, seed=0)
    alibi_r = evaluate_extrapolation("ALiBi", seq_len=512, seed=0)
    assert alibi_r["top1_acc"] > sin_r["top1_acc"]
    assert yarn_r["top1_acc"] > sin_r["top1_acc"]


def test_yarn_mscale_monotonic():
    _, m1 = yarn_ntk_inv_freq(32, seq_len=64, train_len=64)
    _, m4 = yarn_ntk_inv_freq(32, seq_len=256, train_len=64)
    assert m1 == 1.0 and m4 > 1.0


def test_invalid_inputs():
    try:
        evaluate_extrapolation("BAD", seq_len=64)
        assert False
    except ValueError:
        pass
