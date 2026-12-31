"""Exact Subset-Sum solvers: MITM, Dense 1D DP, Bitset-Shift DP, and Suffix-Pruned BnB."""
from __future__ import annotations

from bisect import bisect_left
from typing import List, Tuple


def _validate_inputs(nums: List[int], target: int) -> None:
    if isinstance(target, bool) or not isinstance(target, int):
        raise TypeError("target must be an integer")
    if target < 0:
        raise ValueError("target must be non-negative")
    for x in nums:
        if isinstance(x, bool) or not isinstance(x, int):
            raise TypeError("all elements must be integers")
        if x < 0:
            raise ValueError("all elements must be non-negative")


def subset_sum_mitm(nums: List[int], target: int) -> Tuple[bool, int]:
    """Horowitz-Sahni Meet-in-the-Middle in O(2^(n/2) * n) time.
    Returns (reachable, state_ops).
    """
    _validate_inputs(nums, target)
    if target == 0:
        return True, 1
    if not nums or sum(nums) < target:
        return False, 1

    filtered = [x for x in nums if 0 < x <= target]
    mid = len(filtered) // 2
    left_arr = filtered[:mid]
    right_arr = filtered[mid:]
    ops = 0

    def gen_sums(arr: List[int]) -> List[int]:
        nonlocal ops
        sums = [0]
        for x in arr:
            if x > target:
                continue
            new_sums = []
            for s in sums:
                ns = s + x
                ops += 1
                if ns <= target:
                    new_sums.append(ns)
            sums.extend(new_sums)
        return sums

    left_sums = gen_sums(left_arr)
    right_sums = sorted(set(gen_sums(right_arr)))
    right_len = len(right_sums)

    for ls in left_sums:
        need = target - ls
        idx = bisect_left(right_sums, need)
        ops += 1
        if idx < right_len and right_sums[idx] == need:
            return True, ops
    return False, ops


def subset_sum_dense_dp(nums: List[int], target: int) -> Tuple[bool, int]:
    """Classic 1D boolean DP table in O(n * target) time.
    Returns (reachable, state_ops).
    """
    _validate_inputs(nums, target)
    if target == 0:
        return True, 1
    if not nums or sum(nums) < target:
        return False, 1

    dp = bytearray(target + 1)
    dp[0] = 1
    cur_max = 0
    ops = 0
    for x in nums:
        if x == 0 or x > target:
            continue
        hi = min(target, cur_max + x)
        for s in range(hi, x - 1, -1):
            ops += 1
            if dp[s - x]:
                dp[s] = 1
        cur_max = hi
        if dp[target]:
            return True, ops
    return bool(dp[target]), ops


def subset_sum_bitset_dp(nums: List[int], target: int) -> Tuple[bool, int]:
    """Word-level bit-parallel DP using Python arbitrary-precision integer shifts.
    Note: executes in O(n * target / w) word operations via CPython big-int shifts.
    Returns (reachable, word_ops_estimate).
    """
    _validate_inputs(nums, target)
    if target == 0:
        return True, 1
    if not nums or sum(nums) < target:
        return False, 1

    mask = (1 << (target + 1)) - 1
    bits = 1
    word_ops = 0
    target_bit = 1 << target
    for x in nums:
        if x == 0 or x > target:
            continue
        bits = (bits | (bits << x)) & mask
        word_ops += max(1, (bits.bit_length() + 63) // 64)
        if bits & target_bit:
            return True, word_ops
    return bool(bits & target_bit), word_ops


def subset_sum_bnb(nums: List[int], target: int) -> Tuple[bool, int]:
    """Branch-and-Bound DFS with descending sort and suffix-sum pruning.
    Returns (reachable, nodes_visited).
    """
    _validate_inputs(nums, target)
    if target == 0:
        return True, 1
    filtered = sorted((x for x in nums if 0 < x <= target), reverse=True)
    n = len(filtered)
    if n == 0 or sum(filtered) < target:
        return False, 1

    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + filtered[i]

    nodes = 0
    # Iterative stack: (index, remaining)
    stack = [(0, target)]
    while stack:
        idx, rem = stack.pop()
        nodes += 1
        if rem == 0:
            return True, nodes
        if idx >= n or rem > suffix[idx]:
            continue
        val = filtered[idx]
        # Explore excluding first on stack so including is popped first (DFS)
        stack.append((idx + 1, rem))
        if val <= rem:
            stack.append((idx + 1, rem - val))
    return False, nodes


SOLVERS = {
    "MITM (Horowitz-Sahni)": subset_sum_mitm,
    "Dense 1D DP": subset_sum_dense_dp,
    "Bitset-Shift DP": subset_sum_bitset_dp,
    "Branch-and-Bound": subset_sum_bnb,
}
