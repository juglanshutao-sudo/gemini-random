#!/usr/bin/env python3
"""Kuhn-Munkres (Hungarian) O(n^3) Optimal Linear Assignment Engine with Dual Potential Verification."""
import argparse, itertools, math, random, sys
from typing import List, Tuple

def hungarian_solve(cost_matrix: List[List[float]], maximize: bool = False) -> Tuple[List[Tuple[int, int]], float, List[float], List[float]]:
    """
    Exact O(n^2 * m) shortest-augmenting-path Kuhn-Munkres algorithm for rectangular matrices.
    Returns (assignments[(row, col)], total_cost, u_potentials, v_potentials).
    """
    if not cost_matrix or not cost_matrix[0]:
        return [], 0.0, [], []
    n_rows = len(cost_matrix)
    n_cols = len(cost_matrix[0])
    for row in cost_matrix:
        if len(row) != n_cols:
            raise ValueError("cost_matrix must be rectangular (non-jagged)")
        for val in row:
            if not math.isfinite(float(val)):
                raise ValueError("cost_matrix entries must be finite numbers")

    transposed = False
    mat = [list(map(float, row)) for row in cost_matrix]
    if n_rows > n_cols:
        mat = [[mat[r][c] for r in range(n_rows)] for c in range(n_cols)]
        n_rows, n_cols = n_cols, n_rows
        transposed = True
    work = [[-val for val in row] for row in mat] if maximize else [row[:] for row in mat]
    max_abs = max(abs(val) for row in work for val in row)

    # 1-indexed potentials u[0..n_rows], v[0..n_cols], matching p[0..n_cols]
    u = [0.0] * (n_rows + 1)
    v = [0.0] * (n_cols + 1)
    p = [0] * (n_cols + 1)
    way = [0] * (n_cols + 1)

    for i in range(1, n_rows + 1):
        p[0] = i
        j0 = 0
        minv = [math.inf] * (n_cols + 1)
        used = [False] * (n_cols + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = math.inf
            j1 = 0
            for j in range(1, n_cols + 1):
                if not used[j]:
                    cur = work[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n_cols + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    row_to_col = [-1] * n_rows
    for j in range(1, n_cols + 1):
        if p[j] > 0:
            row_to_col[p[j] - 1] = j - 1

    # Verify dual feasibility & complementary slackness with scale-aware tolerance
    eps = 1e-9 * max(1.0, max_abs)
    for i in range(n_rows):
        for j in range(n_cols):
            assert u[i + 1] + v[j + 1] <= work[i][j] + eps, "Dual feasibility violated"
        cj = row_to_col[i]
        assert abs(u[i + 1] + v[cj + 1] - work[i][cj]) <= eps, "Complementary slackness violated"

    if transposed:
        assign = sorted((row_to_col[r], r) for r in range(n_rows))
    else:
        assign = [(r, row_to_col[r]) for r in range(n_rows)]
    total = sum(cost_matrix[r][c] for r, c in assign)
    return assign, total, u[1:], v[1:]

def _brute_force_opt(mat: List[List[float]], maximize: bool) -> float:
    n_r, n_c = len(mat), len(mat[0])
    best = -math.inf if maximize else math.inf
    if n_r <= n_c:
        for perm in itertools.permutations(range(n_c), n_r):
            val = sum(mat[i][perm[i]] for i in range(n_r))
            best = max(best, val) if maximize else min(best, val)
    else:
        for perm in itertools.permutations(range(n_r), n_c):
            val = sum(mat[perm[j]][j] for j in range(n_c))
            best = max(best, val) if maximize else min(best, val)
    return best

def run_self_test() -> int:
    rng = random.Random(3416)
    checks = 0
    for _ in range(400):
        nr = rng.randint(1, 6)
        nc = rng.randint(1, 6)
        mat = [[rng.randint(-50, 100) for _ in range(nc)] for _ in range(nr)]
        for maximize in (False, True):
            assign, total, _, _ = hungarian_solve(mat, maximize=maximize)
            oracle = _brute_force_opt(mat, maximize=maximize)
            assert abs(total - oracle) < 1e-9, f"Mismatch {total} vs {oracle}"
            assert len(assign) == min(nr, nc)
            assert len({r for r, _ in assign}) == len(assign)
            assert len({c for _, c in assign}) == len(assign)
            checks += 1
    # Stress test 120x120 + large-scale magnitude test (1e12)
    big = [[rng.uniform(-100.0, 100.0) for _ in range(120)] for _ in range(120)]
    assign_b, _, _, _ = hungarian_solve(big, maximize=False)
    assert len(assign_b) == 120
    _, _, _, _ = hungarian_solve([[1e12, 2e12], [3e12, 1.5e12]])
    print(f"SELF-TEST PASSED: {checks} exact brute-force oracle checks (min/max rectangular) + scale-aware dual feasibility + 120x120 stress OK.")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())

if __name__ == "__main__":
    main()
