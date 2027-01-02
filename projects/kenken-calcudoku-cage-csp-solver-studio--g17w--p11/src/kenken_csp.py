"""KenKen / Calcudoku Arithmetic Cage + Latin-Square CSP Solver (V2)."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

Cell = Tuple[int, int]


@dataclass(frozen=True)
class Cage:
    cells: Tuple[Cell, ...]
    op: str  # "=", "+", "-", "*", "/"
    target: int


def cage_satisfied(values: Sequence[int], op: str, target: int) -> bool:
    if op == "=":
        return len(values) == 1 and values[0] == target
    if op == "+":
        return sum(values) == target
    if op == "*":
        prod = 1
        for v in values:
            prod *= v
        return prod == target
    if op == "-":
        return len(values) == 2 and abs(values[0] - values[1]) == target
    if op == "/":
        if len(values) != 2:
            return False
        hi, lo = max(values), min(values)
        return lo != 0 and hi % lo == 0 and (hi // lo) == target
    raise ValueError(f"Unsupported op: {op}")


def cage_partial_feasible(assigned: Sequence[int], remaining: int, n: int, op: str, target: int) -> bool:
    if remaining == 0:
        return cage_satisfied(assigned, op, target)
    if op == "+":
        s = sum(assigned)
        return s + remaining <= target <= s + remaining * n
    if op == "*":
        prod = 1
        for v in assigned:
            prod *= v
        if prod == 0 or target % prod != 0:
            return False
        return 1 <= (target // prod) <= (n ** remaining)
    if op == "-" and len(assigned) == 1 and remaining == 1:
        v = assigned[0]
        return (1 <= v + target <= n) or (1 <= v - target <= n)
    if op == "/" and len(assigned) == 1 and remaining == 1:
        v = assigned[0]
        return (1 <= v * target <= n) or (target > 0 and v % target == 0 and 1 <= v // target <= n)
    return True


class KenKenSolver:
    def __init__(self, size: int, cages: Sequence[Cage]) -> None:
        if size < 1:
            raise ValueError("size must be >= 1")
        self.size = size
        self.cages = list(cages)
        self.cell_to_cage: Dict[Cell, Cage] = {}
        for cage in self.cages:
            if cage.op not in ("=", "+", "-", "*", "/"):
                raise ValueError(f"Unsupported op: {cage.op}")
            if cage.op == "=" and (len(cage.cells) != 1 or not (1 <= cage.target <= size)):
                raise ValueError("Singleton '=' cage must have 1 cell and target in 1..size")
            for r, c in cage.cells:
                if not (0 <= r < size and 0 <= c < size):
                    raise ValueError(f"Cell {(r, c)} out of bounds")
                if (r, c) in self.cell_to_cage:
                    raise ValueError(f"Overlapping cage cell: {(r, c)}")
                self.cell_to_cage[(r, c)] = cage
        if len(self.cell_to_cage) != size * size:
            raise ValueError("Cages must partition the entire N x N grid")
        self.nodes_explored = 0

    def solve_all(self, limit: int = 2) -> List[List[List[int]]]:
        n = self.size
        domains: Dict[Cell, Set[int]] = {(r, c): set(range(1, n + 1)) for r in range(n) for c in range(n)}
        for cage in self.cages:
            if cage.op == "=":
                domains[cage.cells[0]] &= {cage.target}
        assignment: Dict[Cell, int] = {}
        solutions: List[List[List[int]]] = []
        self.nodes_explored = 0

        def backtrack(dom: Dict[Cell, Set[int]]) -> None:
            if len(solutions) >= limit:
                return
            if len(assignment) == n * n:
                solutions.append([[assignment[(r, c)] for c in range(n)] for r in range(n)])
                return
            unassigned = [cell for cell in dom if cell not in assignment]
            cell = min(unassigned, key=lambda c: len(dom[c]))
            if not dom[cell]:
                return
            r, c = cell
            cage = self.cell_to_cage[cell]
            for val in sorted(dom[cell]):
                self.nodes_explored += 1
                assignment[cell] = val
                cage_vals = [assignment[cc] for cc in cage.cells if cc in assignment]
                rem = len(cage.cells) - len(cage_vals)
                if cage_partial_feasible(cage_vals, rem, n, cage.op, cage.target):
                    pruned: List[Tuple[Cell, int]] = []
                    ok = True
                    for k in range(n):
                        for peer in ((r, k), (k, c)):
                            if peer != cell and peer not in assignment and val in dom[peer]:
                                dom[peer].remove(val)
                                pruned.append((peer, val))
                                if not dom[peer]:
                                    ok = False
                    if ok:
                        backtrack(dom)
                    for peer, pv in pruned:
                        dom[peer].add(pv)
                del assignment[cell]
                if len(solutions) >= limit:
                    return

        backtrack(domains)
        return solutions

    def solve(self) -> Optional[List[List[int]]]:
        sols = self.solve_all(limit=1)
        return sols[0] if sols else None


BUILTIN_PUZZLES = {
    "4x4-unique": {
        "size": 4,
        "cages": [
            Cage(((0, 0), (0, 1)), "+", 3),
            Cage(((0, 2), (1, 2)), "-", 2),
            Cage(((0, 3),), "=", 4),
            Cage(((1, 0), (2, 0)), "*", 12),
            Cage(((1, 1), (2, 1)), "/", 4),
            Cage(((1, 3), (2, 3)), "+", 5),
            Cage(((2, 2), (3, 2)), "/", 2),
            Cage(((3, 0), (3, 1)), "+", 5),
            Cage(((3, 3),), "=", 1),
        ],
    },
    "5x5-unique": {
        # Unique solution:
        # [1, 2, 3, 4, 5]
        # [3, 4, 5, 2, 1]
        # [4, 5, 1, 3, 2]
        # [5, 3, 2, 1, 4]
        # [2, 1, 4, 5, 3]
        "size": 5,
        "cages": [
            Cage(((0, 0),), "=", 1),
            Cage(((0, 1),), "=", 2),
            Cage(((0, 2),), "=", 3),
            Cage(((0, 3), (0, 4)), "*", 20),
            Cage(((1, 0), (2, 0)), "+", 7),
            Cage(((1, 1), (1, 2)), "*", 20),
            Cage(((1, 3), (1, 4)), "/", 2),
            Cage(((2, 1), (2, 2)), "-", 4),
            Cage(((2, 3), (3, 3)), "/", 3),
            Cage(((2, 4), (3, 4)), "/", 2),
            Cage(((3, 0),), "=", 5),
            Cage(((3, 1), (3, 2), (4, 2)), "+", 9),
            Cage(((4, 0), (4, 1)), "/", 2),
            Cage(((4, 3), (4, 4)), "+", 8),
        ],
    },
}


def main() -> None:
    ap = argparse.ArgumentParser(description="KenKen CSP Solver (V2)")
    ap.add_argument("--puzzle", choices=list(BUILTIN_PUZZLES.keys()), default="5x5-unique")
    args = ap.parse_args()
    p = BUILTIN_PUZZLES[args.puzzle]
    solver = KenKenSolver(p["size"], p["cages"])
    sols = solver.solve_all(limit=2)
    print(json.dumps({"puzzle": args.puzzle, "unique": len(sols) == 1, "nodes": solver.nodes_explored, "solution": sols[0] if sols else None}, indent=2))


if __name__ == "__main__":
    main()
