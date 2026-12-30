"""Rank aggregation algorithms: Borda, Copeland, Schulze, and exact Kemeny-Young DP."""
from __future__ import annotations
import math
import random
from typing import Dict, List, Sequence, Tuple


def pairwise_matrix(rankings: Sequence[Sequence[int]], m: int) -> List[List[int]]:
    """Build pairwise preference matrix d[i][j] = #voters ranking i strictly ahead of j."""
    d = [[0] * m for _ in range(m)]
    for r in rankings:
        pos = [0] * m
        for idx, cand in enumerate(r):
            pos[cand] = idx
        for i in range(m):
            pi = pos[i]
            row = d[i]
            for j in range(m):
                if pi < pos[j]:
                    row[j] += 1
    return d


def kendall_tau_distance(r1: Sequence[int], r2: Sequence[int]) -> int:
    """Count discordant pairs between two complete rankings of 0..m-1."""
    m = len(r1)
    p1 = [0] * m
    p2 = [0] * m
    for idx, c in enumerate(r1):
        p1[c] = idx
    for idx, c in enumerate(r2):
        p2[c] = idx
    dist = 0
    for i in range(m):
        for j in range(i + 1, m):
            if (p1[i] - p1[j]) * (p2[i] - p2[j]) < 0:
                dist += 1
    return dist


def total_kendall_distance(candidate_ranking: Sequence[int], d: List[List[int]]) -> int:
    """Total Kendall-tau distance from candidate_ranking to all voters using pairwise matrix d."""
    m = len(candidate_ranking)
    cost = 0
    for idx_i in range(m):
        ci = candidate_ranking[idx_i]
        for idx_j in range(idx_i + 1, m):
            cj = candidate_ranking[idx_j]
            cost += d[cj][ci]
    return cost


def condorcet_winner(d: List[List[int]]) -> int | None:
    """Return candidate who strictly beats every other candidate pairwise, or None."""
    m = len(d)
    for i in range(m):
        if all(i == j or d[i][j] > d[j][i] for j in range(m)):
            return i
    return None


def borda_rank(rankings: Sequence[Sequence[int]], m: int) -> List[int]:
    scores = [0] * m
    for r in rankings:
        for pos, cand in enumerate(r):
            scores[cand] += (m - 1 - pos)
    return sorted(range(m), key=lambda c: (-scores[c], c))


def copeland_rank(d: List[List[int]]) -> List[int]:
    m = len(d)
    scores = [0.0] * m
    margins = [0] * m
    for i in range(m):
        for j in range(m):
            if i == j:
                continue
            if d[i][j] > d[j][i]:
                scores[i] += 1.0
            elif d[i][j] == d[j][i]:
                scores[i] += 0.5
            margins[i] += d[i][j] - d[j][i]
    return sorted(range(m), key=lambda c: (-scores[c], -margins[c], c))


def schulze_rank(d: List[List[int]]) -> List[int]:
    """Schulze beatpath widest-path Floyd-Warshall O(m^3) ranking."""
    m = len(d)
    p = [[0] * m for _ in range(m)]
    for i in range(m):
        for j in range(m):
            if i != j and d[i][j] > d[j][i]:
                p[i][j] = d[i][j]
    for k in range(m):
        for i in range(m):
            if i == k:
                continue
            pik = p[i][k]
            if pik == 0:
                continue
            for j in range(m):
                if j == i or j == k:
                    continue
                val = pik if pik < p[k][j] else p[k][j]
                if val > p[i][j]:
                    p[i][j] = val
    wins = [0] * m
    strength = [0] * m
    for i in range(m):
        for j in range(m):
            if i != j and p[i][j] > p[j][i]:
                wins[i] += 1
                strength[i] += p[i][j] - p[j][i]
    return sorted(range(m), key=lambda c: (-wins[c], -strength[c], c))


def kemeny_exact_dp(d: List[List[int]]) -> Tuple[List[int], int]:
    """Exact Kemeny-Young optimal ranking via subset DP O(m^2 * 2^m)."""
    m = len(d)
    if m == 0:
        return [], 0
    full = (1 << m) - 1
    INF = 10 ** 15
    dp = [INF] * (1 << m)
    parent = [-1] * (1 << m)
    dp[0] = 0

    for mask in range(1 << m):
        cur = dp[mask]
        if cur == INF:
            continue
        # Choosing candidate c to append AFTER all candidates in mask
        # Incurs d[c][u] for every u already in mask (since u is ranked before c)
        for c in range(m):
            if mask & (1 << c):
                continue
            add = 0
            tmp = mask
            while tmp:
                lsb = tmp & -tmp
                u = lsb.bit_length() - 1
                add += d[c][u]
                tmp ^= lsb
            nmask = mask | (1 << c)
            ncost = cur + add
            if ncost < dp[nmask]:
                dp[nmask] = ncost
                parent[nmask] = c

    order: List[int] = []
    mask = full
    while mask:
        c = parent[mask]
        order.append(c)
        mask ^= (1 << c)
    order.reverse()
    return order, dp[full]


def sample_mallows_profile(
    m: int,
    n_voters: int,
    phi: float,
    rng: random.Random,
    ground_truth: Sequence[int] | None = None,
) -> Tuple[List[List[int]], List[int]]:
    """Repeated Insertion Model (RIM) exact sampler for Mallows(pi_0, phi)."""
    pi0 = list(ground_truth) if ground_truth is not None else list(range(m))
    rankings: List[List[int]] = []
    for _ in range(n_voters):
        r: List[int] = []
        for idx, item in enumerate(pi0):
            # Insert item at position j in 0..idx with prob proportional to phi^(idx - j)
            weights = [phi ** (idx - j) for j in range(idx + 1)]
            total = sum(weights)
            u = rng.random() * total
            acc = 0.0
            pos = idx
            for j, w in enumerate(weights):
                acc += w
                if u <= acc:
                    pos = j
                    break
            r.insert(pos, item)
        rankings.append(r)
    return rankings, pi0


def build_condorcet_trap_profile(m: int, n_voters: int, rng: random.Random) -> List[List[int]]:
    """Construct a profile where a Condorcet winner exists but Borda can be misled by clones."""
    rankings: List[List[int]] = []
    # 52% rank candidate 0 first, then reversed tail; 48% rank 1..m-1 ahead of 0
    majority = int(n_voters * 0.52)
    tail = list(range(1, m))
    for _ in range(majority):
        t = tail[:]
        rng.shuffle(t)
        rankings.append([0] + t)
    for _ in range(n_voters - majority):
        rankings.append(list(range(1, m)) + [0])
    return rankings
