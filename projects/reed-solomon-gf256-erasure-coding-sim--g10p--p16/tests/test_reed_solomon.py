import itertools
import os
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from reed_solomon_gf256 import gf_mul, gf_inv, build_cauchy_matrix, rs_encode, rs_reconstruct


def test_gf256_and_exhaustive_recovery():
    for a in range(1, 256):
        assert gf_mul(a, gf_inv(a)) == 1
    k, m = 4, 2
    orig = [bytes([(i * 37 + j * 13) % 256 for j in range(32)]) for i in range(k)]
    shards = rs_encode(orig, m)
    for pair in itertools.combinations(range(k + m), m):
        damaged = [None if i in pair else s for i, s in enumerate(shards)]
        assert rs_reconstruct(damaged, k, m) == orig


def test_mismatched_shard_lengths_and_max_gf256_bounds():
    assert len(build_cauchy_matrix(200, 56)) == 256
    try:
        rs_reconstruct([b"ab", b"abcd", b"abcd", b"abcd", None, None], 4, 2)
        assert False, "Should reject mismatched surviving shard lengths"
    except ValueError:
        pass
    try:
        build_cauchy_matrix(200, 57)
        assert False, "Should reject k+m > 256"
    except ValueError:
        pass


if __name__ == "__main__":
    test_gf256_and_exhaustive_recovery()
    test_mismatched_shard_lengths_and_max_gf256_bounds()
    print("P16 V2 tests passed!")
