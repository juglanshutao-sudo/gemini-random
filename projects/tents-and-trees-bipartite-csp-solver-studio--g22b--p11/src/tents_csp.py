"""Tents & Trees Bipartite CSP Solver (Propagation + MRV Backtracking)."""
from typing import Dict, List, Optional, Set, Tuple

Coord = Tuple[int, int]

def ortho_neighbors(r: int, c: int, n: int) -> List[Coord]:
    out = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < n and 0 <= nc < n:
            out.append((nr, nc))
    return out

def king_neighbors(r: int, c: int, n: int) -> List[Coord]:
    out = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n:
                out.append((nr, nc))
    return out

def has_perfect_tree_matching(trees: List[Coord], tents: Set[Coord], n: int) -> bool:
    """Verify exact 1-to-1 orthogonal bipartite matching between trees and tents (Hopcroft-Karp / DFS augmenting)."""
    if len(trees) != len(tents):
        return False
    adj = {t: [nb for nb in ortho_neighbors(t[0], t[1], n) if nb in tents] for t in trees}
    match_tent: Dict[Coord, Coord] = {}

    def dfs(tree: Coord, seen: Set[Coord]) -> bool:
        for nb in adj[tree]:
            if nb in seen:
                continue
            seen.add(nb)
            if nb not in match_tent or dfs(match_tent[nb], seen):
                match_tent[nb] = tree
                return True
        return False

    for t in trees:
        if not dfs(t, set()):
            return False
    return True

def validate_solution(
    n: int,
    trees: List[Coord],
    row_clues: List[int],
    col_clues: List[int],
    tents: Set[Coord],
) -> Tuple[bool, str]:
    tree_set = set(trees)
    if len(tents) != len(trees):
        return False, "Tent count does not equal tree count"
    for r, c in tents:
        if not (0 <= r < n and 0 <= c < n):
            return False, "Tent out of bounds"
        if (r, c) in tree_set:
            return False, "Tent overlaps tree"
        for nr, nc in king_neighbors(r, c, n):
            if (nr, nc) in tents:
                return False, f"Adjacent tents at {(r, c)} and {(nr, nc)}"
    for r in range(n):
        if sum(1 for tr, tc in tents if tr == r) != row_clues[r]:
            return False, f"Row {r} count mismatch"
    for c in range(n):
        if sum(1 for tr, tc in tents if tc == c) != col_clues[c]:
            return False, f"Col {c} count mismatch"
    if not has_perfect_tree_matching(trees, tents, n):
        return False, "No valid 1-to-1 tree-to-tent orthogonal matching"
    return True, "Valid"

def solve_tents(
    n: int,
    trees: List[Coord],
    row_clues: List[int],
    col_clues: List[int],
    max_solutions: int = 2,
) -> Tuple[List[Set[Coord]], Dict[str, int]]:
    """Solve Tents & Trees using tree-variable MRV + row/col/king-adjacency pruning."""
    tree_set = set(trees)
    # Candidate cells for each tree (must be empty & orthogonal to tree)
    domains: List[List[Coord]] = []
    for r, c in trees:
        cands = [nb for nb in ortho_neighbors(r, c, n) if nb not in tree_set and row_clues[nb[0]] > 0 and col_clues[nb[1]] > 0]
        domains.append(cands)

    solutions: List[Set[Coord]] = []
    stats = {"nodes": 0, "pruned": 0}
    row_rem = list(row_clues)
    col_rem = list(col_clues)
    used_tents: Set[Coord] = set()
    assigned: List[Optional[Coord]] = [None] * len(trees)

    def backtrack(num_assigned: int) -> None:
        if len(solutions) >= max_solutions:
            return
        stats["nodes"] += 1
        if num_assigned == len(trees):
            if all(x == 0 for x in row_rem) and all(x == 0 for x in col_rem):
                sol = set(used_tents)
                if sol not in solutions:
                    solutions.append(sol)
            return

        # MRV: pick unassigned tree with fewest currently legal candidates
        best_idx = -1
        best_cands: Optional[List[Coord]] = None
        for i in range(len(trees)):
            if assigned[i] is not None:
                continue
            legal = []
            for r, c in domains[i]:
                if (r, c) in used_tents:
                    continue
                if row_rem[r] <= 0 or col_rem[c] <= 0:
                    continue
                if any(nb in used_tents for nb in king_neighbors(r, c, n)):
                    continue
                legal.append((r, c))
            if not legal:
                stats["pruned"] += 1
                return
            if best_cands is None or len(legal) < len(best_cands):
                best_idx = i
                best_cands = legal
                if len(best_cands) == 1:
                    break

        assert best_cands is not None
        for r, c in best_cands:
            assigned[best_idx] = (r, c)
            used_tents.add((r, c))
            row_rem[r] -= 1
            col_rem[c] -= 1
            backtrack(num_assigned + 1)
            row_rem[r] += 1
            col_rem[c] += 1
            used_tents.remove((r, c))
            assigned[best_idx] = None
            if len(solutions) >= max_solutions:
                return

    backtrack(0)
    return solutions, stats

PRESETS = {
    "5x5_classic": {
        "n": 5,
        "trees": [(0, 1), (1, 4), (2, 0), (3, 2), (4, 4)],
        "row_clues": [2, 0, 1, 1, 1],
        "col_clues": [1, 1, 1, 1, 1],
    },
    "6x6_meadow": {
        "n": 6,
        "trees": [(0, 0), (0, 4), (1, 2), (2, 5), (3, 1), (4, 3), (5, 0), (5, 5)],
        "row_clues": [2, 1, 1, 1, 1, 2],
        "col_clues": [1, 2, 1, 1, 2, 1],
    },
}
