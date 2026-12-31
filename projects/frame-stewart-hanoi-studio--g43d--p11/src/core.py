"""4-Peg Towers of Hanoi (Reve's Puzzle) Frame-Stewart exact optimal DP & move verifier."""
from __future__ import annotations

from typing import List, Tuple


def frame_stewart_table(max_n: int) -> Tuple[List[int], List[int]]:
    """Compute exact Frame-Stewart optimal move counts F(n) and split k*(n) for 0..max_n.
    Proven optimal for 4 pegs by Bousch (2014).
    """
    if isinstance(max_n, bool) or not isinstance(max_n, int) or max_n < 0:
        raise ValueError("max_n must be a non-negative integer")
    dp = [0] * (max_n + 1)
    split = [0] * (max_n + 1)
    if max_n >= 1:
        dp[1] = 1
        split[1] = 0
    for n in range(2, max_n + 1):
        best = None
        best_k = 1
        for k in range(1, n):
            cand = 2 * dp[k] + (1 << (n - k)) - 1
            if best is None or cand < best:
                best = cand
                best_k = k
        dp[n] = best
        split[n] = best_k
    return dp, split


def _hanoi3(n: int, src: int, dst: int, aux: int, out: List[Tuple[int, int]]) -> None:
    if n <= 0:
        return
    _hanoi3(n - 1, src, aux, dst, out)
    out.append((src, dst))
    _hanoi3(n - 1, aux, dst, src, out)


def generate_frame_stewart_moves(n: int, src: int = 0, dst: int = 3, aux1: int = 1, aux2: int = 2) -> List[Tuple[int, int]]:
    """Generate exact optimal 4-peg move sequence (src_peg, dst_peg)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")
    pegs_arg = (src, dst, aux1, aux2)
    if any(isinstance(p, bool) or not isinstance(p, int) for p in pegs_arg) or set(pegs_arg) != {0, 1, 2, 3}:
        raise ValueError("src, dst, aux1, aux2 must be a permutation of {0, 1, 2, 3}")
    _, split = frame_stewart_table(n)
    moves: List[Tuple[int, int]] = []

    def rec(m: int, s: int, d: int, a1: int, a2: int) -> None:
        if m == 0:
            return
        if m == 1:
            moves.append((s, d))
            return
        k = split[m]
        rec(k, s, a1, a2, d)
        _hanoi3(m - k, s, d, a2, moves)
        rec(k, a1, d, s, a2)

    rec(n, src, dst, aux1, aux2)
    return moves


def verify_moves(n: int, moves: List[Tuple[int, int]], src: int = 0, dst: int = 3) -> bool:
    """Simulate 4 pegs and verify every move obeys Hanoi size ordering and ends at dst."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")
    if any(isinstance(p, bool) or p not in (0, 1, 2, 3) for p in (src, dst)) or src == dst:
        raise ValueError("src and dst must be distinct pegs in 0..3")
    pegs: List[List[int]] = [[] for _ in range(4)]
    pegs[src] = list(range(n, 0, -1))
    for u, v in moves:
        if u not in (0, 1, 2, 3) or v not in (0, 1, 2, 3) or u == v:
            return False
        if not pegs[u]:
            return False
        disk = pegs[u].pop()
        if pegs[v] and pegs[v][-1] < disk:
            return False
        pegs[v].append(disk)
    return pegs[dst] == list(range(n, 0, -1)) and all(len(pegs[i]) == 0 for i in range(4) if i != dst)
