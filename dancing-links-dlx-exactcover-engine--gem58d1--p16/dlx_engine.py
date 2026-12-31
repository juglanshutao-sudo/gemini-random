#!/usr/bin/env python3
"""
P16: Knuth Algorithm X / Dancing Links (DLX) Exact Cover Engine
Batch: 20261231-gem-58d1 (gem58d1)
Supports primary + optional secondary columns (e.g., N-Queens diagonals) with MRV column selection.
"""
import argparse
import sys
import time


class DLXNode:
    __slots__ = ("L", "R", "U", "D", "C", "row_id")

    def __init__(self, col=None, row_id=-1):
        self.L = self.R = self.U = self.D = self
        self.C = col
        self.row_id = row_id


class ColumnHeader(DLXNode):
    __slots__ = ("size", "name")

    def __init__(self, name):
        super().__init__(self, -1)
        self.size = 0
        self.name = name


class DancingLinks:
    """Knuth (2000) Dancing Links exact cover solver with primary & secondary columns."""

    def __init__(self, n_primary: int, n_secondary: int = 0):
        self.header = ColumnHeader("ROOT")
        self.cols = []
        prev = self.header
        for i in range(n_primary):
            c = ColumnHeader(i)
            self.cols.append(c)
            c.L = prev
            c.R = self.header
            prev.R = c
            self.header.L = c
            prev = c
        for j in range(n_secondary):
            c = ColumnHeader(n_primary + j)
            self.cols.append(c)  # Secondary columns are NOT linked into header L/R

    def add_row(self, row_id, col_indices):
        first = None
        for ci in col_indices:
            col = self.cols[ci]
            node = DLXNode(col, row_id)
            # Insert at bottom of column
            node.U = col.U
            node.D = col
            col.U.D = node
            col.U = node
            col.size += 1
            if first is None:
                first = node
            else:
                node.L = first.L
                node.R = first
                first.L.R = node
                first.L = node

    def cover(self, col: ColumnHeader):
        col.R.L = col.L
        col.L.R = col.R
        i = col.D
        while i is not col:
            j = i.R
            while j is not i:
                j.D.U = j.U
                j.U.D = j.D
                j.C.size -= 1
                j = j.R
            i = i.D

    def uncover(self, col: ColumnHeader):
        i = col.U
        while i is not col:
            j = i.L
            while j is not i:
                j.C.size += 1
                j.D.U = j
                j.U.D = j
                j = j.L
            i = i.U
        col.R.L = col
        col.L.R = col

    def solve(self, limit=None):
        sol = []
        results = []

        def search():
            if limit is not None and len(results) >= limit:
                return
            if self.header.R is self.header:
                results.append(sol[:])
                return
            # MRV heuristic: pick primary column with minimum size
            c = self.header.R
            cur = c.R
            while cur is not self.header:
                if cur.size < c.size:
                    c = cur
                    if c.size == 0:
                        return
                cur = cur.R
            self.cover(c)
            r = c.D
            while r is not c:
                if limit is not None and len(results) >= limit:
                    break
                sol.append(r.row_id)
                j = r.R
                while j is not r:
                    self.cover(j.C)
                    j = j.R
                search()
                sol.pop()
                j = r.L
                while j is not r:
                    self.uncover(j.C)
                    j = j.L
                r = r.D
            self.uncover(c)

        search()
        return results


def solve_nqueens_count(n: int) -> int:
    # Primary: n rows + n cols; Secondary: (2n-1) diag1 + (2n-1) diag2
    dlx = DancingLinks(2 * n, 2 * (2 * n - 1))
    for r in range(n):
        for c in range(n):
            d1 = 2 * n + (r + c)
            d2 = 2 * n + (2 * n - 1) + (r - c + n - 1)
            dlx.add_row((r, c), [r, n + c, d1, d2])
    return len(dlx.solve())


def solve_sudoku(board_str: str):
    dlx = DancingLinks(324, 0)
    for r in range(9):
        for c in range(9):
            ch = board_str[r * 9 + c]
            digits = [int(ch)] if ch in "123456789" else range(1, 10)
            b = (r // 3) * 3 + (c // 3)
            for d in digits:
                dlx.add_row((r, c, d), [
                    r * 9 + c,
                    81 + r * 9 + (d - 1),
                    162 + c * 9 + (d - 1),
                    243 + b * 9 + (d - 1),
                ])
    return dlx.solve(limit=2)


def self_test() -> int:
    # 1. OEIS A000170 N-Queens exact solution counts for N=1..10
    expected = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92, 9: 352, 10: 724}
    t0 = time.perf_counter()
    for n, exp in expected.items():
        got = solve_nqueens_count(n)
        assert got == exp, f"N-Queens({n}): expected {exp}, got {got}"
    nq_ms = (time.perf_counter() - t0) * 1000.0

    # 2. Classic 9x9 Sudoku exact unique solution test
    puzzle = "530070000600195000098000060800060003400803001700020006060000280000419005000080079"
    t1 = time.perf_counter()
    sols = solve_sudoku(puzzle)
    sd_ms = (time.perf_counter() - t1) * 1000.0
    assert len(sols) == 1, f"Expected unique Sudoku solution, got {len(sols)}"
    grid = [[0] * 9 for _ in range(9)]
    for r, c, d in sols[0]:
        grid[r][c] = d
    for i in range(9):
        assert sorted(grid[i]) == list(range(1, 10))
        assert sorted(grid[r][i] for r in range(9)) == list(range(1, 10))
    print(f"DLX SELF-TEST PASS: nqueens_1_to_10_ms={nq_ms:.2f}, sudoku_unique_ms={sd_ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Knuth Dancing Links (DLX) Exact Cover Engine")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--nqueens", type=int, help="Count N-Queens solutions for given N")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if args.nqueens is not None:
        print(f"N-Queens({args.nqueens}) = {solve_nqueens_count(args.nqueens)}")
        sys.exit(0)
    ap.error("Provide --self-test or --nqueens N")


if __name__ == "__main__":
    main()
