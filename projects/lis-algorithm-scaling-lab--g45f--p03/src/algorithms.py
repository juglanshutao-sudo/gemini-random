"""Four Longest Increasing Subsequence (LIS) algorithms: O(n^2) DP, Patience Binary Search, Fenwick BIT, Segment Tree."""

from __future__ import annotations

from bisect import bisect_left
from typing import Sequence


def lis_dp_quadratic(seq: Sequence[int]) -> int:
    n = len(seq)
    if n == 0:
        return 0
    dp = [1] * n
    best = 1
    for i in range(n):
        xi = seq[i]
        cur = 1
        for j in range(i):
            if seq[j] < xi and dp[j] + 1 > cur:
                cur = dp[j] + 1
        dp[i] = cur
        if cur > best:
            best = cur
    return best


def lis_patience_binary(seq: Sequence[int]) -> int:
    tails: list[int] = []
    for x in seq:
        idx = bisect_left(tails, x)
        if idx == len(tails):
            tails.append(x)
        else:
            tails[idx] = x
    return len(tails)


def lis_fenwick_bit(seq: Sequence[int]) -> int:
    if not seq:
        return 0
    uniq = sorted(set(seq))
    rank = {v: i + 1 for i, v in enumerate(uniq)}
    m = len(uniq)
    bit = [0] * (m + 1)
    best = 0
    for x in seq:
        r = rank[x]
        # Query prefix max strictly less than r
        q = 0
        i = r - 1
        while i > 0:
            if bit[i] > q:
                q = bit[i]
            i -= i & -i
        cand = q + 1
        if cand > best:
            best = cand
        i = r
        while i <= m:
            if cand > bit[i]:
                bit[i] = cand
            i += i & -i
    return best


def lis_segment_tree(seq: Sequence[int]) -> int:
    if not seq:
        return 0
    uniq = sorted(set(seq))
    rank = {v: i for i, v in enumerate(uniq)}
    m = len(uniq)
    size = 1
    while size < m:
        size <<= 1
    tree = [0] * (2 * size)
    best = 0
    for x in seq:
        r = rank[x]
        # Range max on [0, r)
        l, ri = size, size + r
        q = 0
        while l < ri:
            if l & 1:
                if tree[l] > q:
                    q = tree[l]
                l += 1
            if ri & 1:
                ri -= 1
                if tree[ri] > q:
                    q = tree[ri]
            l >>= 1
            ri >>= 1
        cand = q + 1
        if cand > best:
            best = cand
        pos = size + r
        if cand > tree[pos]:
            tree[pos] = cand
            pos >>= 1
            while pos:
                nv = tree[pos << 1] if tree[pos << 1] >= tree[(pos << 1) | 1] else tree[(pos << 1) | 1]
                if nv == tree[pos]:
                    break
                tree[pos] = nv
                pos >>= 1
    return best
