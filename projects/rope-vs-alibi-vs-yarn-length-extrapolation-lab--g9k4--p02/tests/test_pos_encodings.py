import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from pos_encodings import evaluate_extrapolation, yarn_ntk_inv_freq


def test_in_distribution_and_extrapolation():
    # At L=64 all methods have valid non-negative target indices and above-chance accuracy
    for m in ["Sinusoidal", "RoPE", "YaRN-NTK", "ALiBi"]:
        r64 = evaluate_extrapolation(m, seq_len=64, n_queries=32, seed=0)
        assert r64["top1_acc"] > 0.10, f"{m} failed at L=64: {r64}"
    # At L=512 ALiBi and YaRN-NTK outperform plain Sinusoidal
    sin_512 = evaluate_extrapolation("Sinusoidal", seq_len=512, n_queries=32, seed=0)
    alibi_512 = evaluate_extrapolation("ALiBi", seq_len=512, n_queries=32, seed=0)
    yarn_512 = evaluate_extrapolation("YaRN-NTK", seq_len=512, n_queries=32, seed=0)
    assert alibi_512["target_nll"] < sin_512["target_nll"]
    assert yarn_512["target_nll"] < rope_512["target_nll"]
    assert alibi_512["target_nll"] < sin_512["target_nll"]


def test_yarn_mscale_and_guards():
    _, m1 = yarn_ntk_inv_freq(32, seq_len=64, train_len=64)
    _, m4 = yarn_ntk_inv_freq(32, seq_len=256, train_len=64)
    assert m1 == 1.0 and m4 > 1.0
    try:
        evaluate_extrapolation("RoPE", seq_len=64, n_queries=64)
        assert False, "Should reject n_queries > seq_len - max_delta"
    except ValueError:
        pass
