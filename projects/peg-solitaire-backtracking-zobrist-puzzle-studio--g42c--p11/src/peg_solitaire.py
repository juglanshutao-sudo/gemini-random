import random
from dataclasses import dataclass

ENGLISH_MASK = [
    "  OOO  ",
    "  OOO  ",
    "OOOOOOO",
    "OOO.OOO",
    "OOOOOOO",
    "  OOO  ",
    "  OOO  ",
]


@dataclass
class SearchResult:
    solution: list | None
    nodes: int
    truncated: bool


def parse_board(lines: list[str]) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    valid: set[tuple[int, int]] = set()
    pegs: set[tuple[int, int]] = set()
    for r, row in enumerate(lines):
        for c, ch in enumerate(row):
            if ch in ("O", "."):
                valid.add((r, c))
                if ch == "O":
                    pegs.add((r, c))
    return valid, pegs


def legal_moves(valid: set[tuple[int, int]], pegs: set[tuple[int, int]]) -> list[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]]:
    moves = []
    for r, c in sorted(pegs):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            mid = (r + dr, c + dc)
            dst = (r + 2 * dr, c + 2 * dc)
            if mid in pegs and dst in valid and dst not in pegs:
                moves.append(((r, c), mid, dst))
    return moves


def solve_peg_solitaire_detailed(
    valid: set[tuple[int, int]],
    start_pegs: set[tuple[int, int]],
    target_pegs: int = 1,
    max_nodes: int = 50000,
) -> SearchResult:
    """DFS backtracking solver with incremental 64-bit Zobrist transposition hashing."""
    rng = random.Random(20270101)
    zobrist = {cell: rng.getrandbits(64) for cell in sorted(valid)}
    visited: set[int] = set()
    nodes = 0
    truncated = False

    h0 = 0
    for p in start_pegs:
        h0 ^= zobrist[p]

    def dfs(pegs: set[tuple[int, int]], h: int, path: list):
        nonlocal nodes, truncated
        if len(pegs) <= target_pegs:
            return path
        if nodes >= max_nodes:
            truncated = True
            return None
        if h in visited:
            return None
        visited.add(h)
        nodes += 1
        for mv in legal_moves(valid, pegs):
            src, mid, dst = mv
            pegs.remove(src)
            pegs.remove(mid)
            pegs.add(dst)
            nh = h ^ zobrist[src] ^ zobrist[mid] ^ zobrist[dst]
            res = dfs(pegs, nh, path + [mv])
            if res is not None:
                return res
            pegs.remove(dst)
            pegs.add(mid)
            pegs.add(src)
        return None

    sol = dfs(set(start_pegs), h0, [])
    return SearchResult(solution=sol, nodes=nodes, truncated=truncated)


def solve_peg_solitaire(valid: set[tuple[int, int]], start_pegs: set[tuple[int, int]], target_pegs: int = 1, max_nodes: int = 50000):
    return solve_peg_solitaire_detailed(valid, start_pegs, target_pegs=target_pegs, max_nodes=max_nodes).solution
