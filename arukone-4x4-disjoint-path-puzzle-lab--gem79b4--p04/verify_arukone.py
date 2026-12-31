#!/usr/bin/env python3
"""Exact solver and uniqueness verifier for 4x4 Arukone (Full-Grid Numberlink) puzzles."""
from __future__ import annotations

N = 4

PRESETS = {
    "AK-1": {
        "name": "AK-1 · 满盘拓扑连线 (Unique)",
        "pairs": {1: (4, 10), 2: (9, 15), 3: (0, 11)},
    },
    "AK-2": {
        "name": "AK-2 · 绕行不相交路 (Unique)",
        "pairs": {1: (4, 9), 2: (8, 11), 3: (0, 7)},
    },
}

def solve_arukone(pairs: dict[int, tuple[int, int]], limit: int = 5) -> list[list[int]]:
    adj = {}
    for r in range(N):
        for c in range(N):
            nb = []
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < N and 0 <= nc < N:
                    nb.append(nr * N + nc)
            adj[r * N + c] = nb
    labels = sorted(pairs.keys())
    grid = [0] * (N * N)
    for k, (s, t) in pairs.items():
        grid[s] = k
        grid[t] = k
    sols: list[list[int]] = []

    def bt(idx: int, cur: int, target: int, label: int, used: int) -> None:
        if len(sols) >= limit:
            return
        if cur == target:
            if idx + 1 == len(labels):
                if used == N * N:
                    sols.append(list(grid))
                return
            nl = labels[idx + 1]
            ns, nt = pairs[nl]
            bt(idx + 1, ns, nt, nl, used)
            return
        for nb in adj[cur]:
            if nb == target:
                bt(idx, target, target, label, used)
            elif grid[nb] == 0:
                grid[nb] = label
                bt(idx, nb, target, label, used + 1)
                grid[nb] = 0

    s0, t0 = pairs[labels[0]]
    bt(0, s0, t0, labels[0], 2 * len(labels))
    return sols

def main() -> None:
    for key, p in PRESETS.items():
        sols = solve_arukone(p["pairs"], limit=5)
        assert len(sols) == 1, f"{key} expected 1 solution, got {len(sols)}"
        print(f"[PASS] {key}: SOLUTIONS={len(sols)} grid={''.join(map(str, sols[0]))}")

if __name__ == "__main__":
    main()
