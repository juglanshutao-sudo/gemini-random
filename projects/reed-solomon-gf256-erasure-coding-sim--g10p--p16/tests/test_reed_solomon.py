import itertools
import os
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from reed_solomon_gf256 import gf_mul, gf_inv, rs_encode, rs_reconstruct


def test_gf256_field_axioms():
    for a in range(1, 256):
        assert gf_mul(a, gf_inv(a)) == 1


def test_exhaustive_erasure_recovery_k4_m2():
    k, m = 4, 2
    orig = [bytes([(i * 37 + j * 13) % 256 for j in range(32)]) for i in range(k)]
    shards = rs_encode(orig, m)
    # Every possible pair of 2 erasures out of 6 shards must recover identically
    for erased_pair in itertools.combinations(range(k + m), m):
        damaged = [None if i in erased_pair else s for i, s in enumerate(shards)]
        rec = rs_reconstruct(damaged, k, m)
        assert rec == orig, f"Failed recovery for erasures {erased_pair}"


def test_insufficient_shards_raises():
    k, m = 4, 2
    orig = [os.urandom(16) for _ in range(k)]
    shards = rs_encode(orig, m)
    damaged = [None, None, None, shards[3], shards[4], shards[5]]
    try:
        rs_reconstruct(damaged, k, m)
        assert False, "Should raise ValueError when >m shards erased"
    except ValueError:
        pass


if __name__ == "__main__":
    test_gf256_field_axioms()
    test_exhaustive_erasure_recovery_k4_m2()
    test_insufficient_shards_raises()
    print("P16 tests passed!")
