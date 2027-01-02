"""Longest Common Subsequence (LCS) algorithm suite for scaling benchmarks (V2).

Implements exact LCS algorithms across both full-reconstruction and length-only tracks:
1. Classic 2D DP (full reconstruction) + 2-Row DP (length-only, O(min(n,m)) space)
2. Hirschberg Linear-Space Divide-and-Conquer (swaps to guarantee O(min(n,m)) space)
3. Hunt-Szymanski Sparse-Match (O((r+n) log n); note O(n^2) memory on dense small alphabets)
4. Allison-Dix / Hyyro Bit-Parallel LCS (length-only, O(n * ceil(m/w)) bitmask)
"""
from __future__ import annotations

import bisect
from collections import defaultdict
from typing import Dict, List, Tuple


def lcs_dp_2d(a: str, b: str) -> Tuple[int, str]:
    """Classic O(n*m) bottom-up 2D DP with full sequence reconstruction."""
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0, ""
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        ai = a[i - 1]
        row = dp[i]
        prev = dp[i - 1]
        for j in range(1, m + 1):
            if ai == b[j - 1]:
                row[j] = prev[j - 1] + 1
            else:
                v1 = prev[j]
                v2 = row[j - 1]
                row[j] = v1 if v1 >= v2 else v2
    out: List[str] = []
    i, j = n, m
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            out.append(a[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    out.reverse()
    seq = "".join(out)
    return len(seq), seq


def _lcs_row(a: str, b: str) -> List[int]:
    m = len(b)
    prev = [0] * (m + 1)
    curr = [0] * (m + 1)
    for ch in a:
        for j in range(1, m + 1):
            if ch == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                v1 = prev[j]
                v2 = curr[j - 1]
                curr[j] = v1 if v1 >= v2 else v2
        prev, curr = curr, prev
    return prev


def lcs_dp_2row_len(a: str, b: str) -> int:
    """Length-only 2-row DP using O(min(n, m)) auxiliary space."""
    if not a or not b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    return _lcs_row(a, b)[-1]


def lcs_hirschberg(a: str, b: str) -> Tuple[int, str]:
    """Hirschberg O(n*m) time, O(min(n,m)) space divide-and-conquer LCS.

    Swaps inputs if len(a) < len(b) so the shorter string always bounds DP row width.
    """
    if len(a) < len(b):
        a, b = b, a

    def solve(x: str, y: str) -> str:
        nx, ny = len(x), len(y)
        if nx == 0 or ny == 0:
            return ""
        if nx == 1:
            return x if x in y else ""
        if ny == 1:
            return y if y in x else ""
        mid = nx // 2
        left = _lcs_row(x[:mid], y)
        right = _lcs_row(x[mid:][::-1], y[::-1])
        best_k = 0
        best_val = -1
        for k in range(ny + 1):
            val = left[k] + right[ny - k]
            if val > best_val:
                best_val = val
                best_k = k
        return solve(x[:mid], y[:best_k]) + solve(x[mid:], y[best_k:])

    seq = solve(a, b)
    return len(seq), seq


def lcs_hunt_szymanski(a: str, b: str) -> Tuple[int, str]:
    """Hunt-Szymanski O((r + n) log n) sparse-match LCS with reconstruction.

    Optimal when match count r << n*m (large alphabets); uses O(r) memory on dense matches.
    """
    if not a or not b:
        return 0, ""
    positions: Dict[str, List[int]] = defaultdict(list)
    for idx in range(len(b) - 1, -1, -1):
        positions[b[idx]].append(idx)

    tails: List[int] = []
    nodes: List[Tuple[int, int]] = []
    tail_nodes: List[int] = []

    for ch in a:
        pos_list = positions.get(ch)
        if not pos_list:
            continue
        for j in pos_list:
            k = bisect.bisect_left(tails, j)
            prev_node = tail_nodes[k - 1] if k > 0 else -1
            node_id = len(nodes)
            nodes.append((j, prev_node))
            if k == len(tails):
                tails.append(j)
                tail_nodes.append(node_id)
            else:
                tails[k] = j
                tail_nodes[k] = node_id

    if not tail_nodes:
        return 0, ""
    out: List[str] = []
    cur = tail_nodes[-1]
    while cur != -1:
        b_idx, cur = nodes[cur]
        out.append(b[b_idx])
    out.reverse()
    seq = "".join(out)
    return len(seq), seq


def lcs_bit_parallel_len(a: str, b: str) -> int:
    """Allison-Dix / Hyyro bit-parallel LCS length using Python big-int bitmasks."""
    if not a or not b:
        return 0
    if len(a) > len(b):
        a, b = b, a
    n = len(a)
    char_masks: Dict[str, int] = {}
    bit = 1
    for ch in a:
        char_masks[ch] = char_masks.get(ch, 0) | bit
        bit <<= 1
    full_mask = (1 << n) - 1
    S = full_mask
    for ch in b:
        pm = char_masks.get(ch, 0)
        u = S & pm
        S = ((S + u) | (S - u)) & full_mask
    return n - S.bit_count()


def is_subsequence(sub: str, full: str) -> bool:
    it = iter(full)
    return all(ch in it for ch in sub)
