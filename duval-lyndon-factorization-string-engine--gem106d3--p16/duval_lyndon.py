#!/usr/bin/env python3
"""
P16: Duval (1983) Linear-Time Lyndon Factorization & Minimal Cyclic Rotation Engine
Batch: 20270102-gem-106d3 (gem106d3)
"""
import argparse
import random
import sys
import time


def duval_lyndon_factorization(s: str) -> list:
    """Decompose s into non-increasing Lyndon words w_1 >= w_2 >= ... >= w_k in O(n) time and O(1) aux space."""
    n = len(s)
    res = []
    i = 0
    while i < n:
        j = i + 1
        k = i
        while j < n and s[k] <= s[j]:
            if s[k] < s[j]:
                k = i
            else:
                k += 1
            j += 1
        period = j - k
        while i <= k:
            res.append(s[i:i + period])
            i += period
    return res


def is_lyndon(w: str) -> bool:
    """Reference O(n^2) check: w is strictly smaller than all its non-empty proper suffixes."""
    return bool(w) and all(w < w[i:] for i in range(1, len(w)))


def min_cyclic_rotation(s: str) -> str:
    """Find lexicographically smallest cyclic rotation of s in O(n) using Duval on s+s."""
    if not s:
        return ""
    n = len(s)
    ss = s + s
    i = 0
    ans = 0
    while i < n:
        ans = i
        j = i + 1
        k = i
        while j < 2 * n and ss[k] <= ss[j]:
            if ss[k] < ss[j]:
                k = i
            else:
                k += 1
            j += 1
        period = j - k
        while i <= k:
            i += period
    return ss[ans:ans + n]


def self_test() -> int:
    rng = random.Random(20270102)
    # 1. Edge cases
    assert duval_lyndon_factorization("") == []
    assert duval_lyndon_factorization("a") == ["a"]
    assert duval_lyndon_factorization("aaaa") == ["a", "a", "a", "a"]
    assert min_cyclic_rotation("") == ""
    assert min_cyclic_rotation("baca") == "abac"

    # 2. 1,500 random differential fuzz tests across small & medium alphabets
    for step in range(1500):
        alpha = "ab" if step % 2 == 0 else "abcd"
        length = rng.randint(1, 28)
        s = "".join(rng.choice(alpha) for _ in range(length))
        factors = duval_lyndon_factorization(s)
        assert "".join(factors) == s, f"Concat mismatch on {s}"
        assert all(is_lyndon(w) for w in factors), f"Non-Lyndon factor on {s}: {factors}"
        assert all(factors[i] >= factors[i + 1] for i in range(len(factors) - 1)), f"Not non-increasing on {s}"
        got_rot = min_cyclic_rotation(s)
        ref_rot = min(s[k:] + s[:k] for k in range(len(s)))
        assert got_rot == ref_rot, f"Min rotation mismatch on {s}: {got_rot} != {ref_rot}"

    # 3. Microbenchmark on 100k-char string
    big = "".join(rng.choice("abcd") for _ in range(100000))
    t0 = time.perf_counter()
    facs = duval_lyndon_factorization(big)
    t_fac = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    _ = min_cyclic_rotation(big[:20000])
    t_rot = (time.perf_counter() - t1) * 1000.0
    print(f"DUVAL LYNDON SELF-TEST PASS: fuzz=1500, big100k_factors={len(facs)}, fac_100k_ms={t_fac:.2f}, rot_20k_ms={t_rot:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Duval Lyndon Factorization Engine")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("text", nargs="?")
    args = ap.parse_args()
    if args.self_test or not args.text:
        sys.exit(self_test())
    print("Factors:", duval_lyndon_factorization(args.text))
    print("Min rotation:", min_cyclic_rotation(args.text))
