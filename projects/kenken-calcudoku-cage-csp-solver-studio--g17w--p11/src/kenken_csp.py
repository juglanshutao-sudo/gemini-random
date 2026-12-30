"""KenKen / Calcudoku Arithmetic Cage + Latin-Square CSP Solver."""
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
        if len(values) != 2:
            return False
        return abs(values[0] - values[1]) == target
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
        return s + remaining * 1 <= target <= s + remaining * n
    if op == "*":
        prod = 1
        for v in assigned:
            prod *= v
        if prod == 0 or target % prod != 0:
            return False
        rem_target = target // prod
        return 1 <= rem_target <= (n ** remaining)
    return True


class KenKenSolver:
    """MRV + Forward-Checking CSP solver for N x N KenKen puzzles."""

    def __init__(self, size: int, cages: Sequence[Cage]) -> None:
        self.size = size
        self.cages = list(cages)
        self.cell_to_cage: Dict[Cell, Cage] = {}
        for cage in self.cages:
            for c in cage.cells:
                if c in self.cell_to_cage:
                    raise ValueError(f"Overlapping cage cell: {c}")
                self.cell_to_cage[c] = cage
        if len(self.cell_to_cage) != size * size:
            raise ValueError("Cages must partition the entire N x N grid")
        self.nodes_explored = 0

    def solve_all(self, limit: int = 2) -> List[List[List[int]]]:
        n = self.size
        domains: Dict[Cell, Set[int]] = {
            (r, c): set(range(1, n + 1)) for r in range(n) for c in range(n)
        }
        # Prune singleton cages immediately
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
                grid = [[assignment[(r, c)] for c in range(n)] for r in range(n)]
                solutions.append(grid)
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
    "4x4-classic": {
        "size": 4,
        "cages": [
            Cage(((0, 0), (1, 0)), "+", 7),
            Cage(((0, 1), (0, 2)), "/", 2),
            Cage(((0, 3), (1, 3)), "-", 1),
            Cage(((1, 1), (1, 2)), "*", 6),
            Cage(((2, 0), (3, 0)), "-", 1),
            Cage(((2, 1), (2, 2)), "+", 5),
            Cage(((2, 3), (3, 3)), "*", 12),
            Cage(((3, 1), (3, 2)), "/", 2),
        ],
    },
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
}


def main() -> None:
    ap = argparse.ArgumentParser(description="KenKen CSP Solver")
    ap.add_argument("--puzzle", choices=list(BUILTIN_PUZZLES.keys()), default="4x4-unique")
    args = ap.parse_args()
    p = BUILTIN_PUZZLES[args.puzzle]
    solver = KenKenSolver(p["size"], p["cages"])
    sols = solver.solve_all(limit=2)
    print(
        json.dumps(
            {
                "puzzle": args.puzzle,
                "solutions_found": len(sols),
                "unique": len(sols) == 1,
                "nodes_explored": solver.nodes_explored,
                "solution": sols[0] if sols else None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
