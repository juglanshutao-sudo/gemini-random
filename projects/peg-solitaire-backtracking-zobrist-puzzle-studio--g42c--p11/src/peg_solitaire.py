ENGLISH_MASK = [
    "  OOO  ",
    "  OOO  ",
    "OOOOOOO",
    "OOO.OOO",
    "OOOOOOO",
    "  OOO  ",
    "  OOO  ",
]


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


def solve_peg_solitaire(valid: set[tuple[int, int]], start_pegs: set[tuple[int, int]], target_pegs: int = 1, max_nodes: int = 50000):
    """DFS backtracking solver with transposition-table memoization."""
    visited: set[frozenset[tuple[int, int]]] = set()
    nodes = 0

    def dfs(pegs: set[tuple[int, int]], path: list):
        nonlocal nodes
        if len(pegs) <= target_pegs:
            return path
        if nodes >= max_nodes:
            return None
        key = frozenset(pegs)
        if key in visited:
            return None
        visited.add(key)
        nodes += 1
        for mv in legal_moves(valid, pegs):
            src, mid, dst = mv
            pegs.remove(src)
            pegs.remove(mid)
            pegs.add(dst)
            res = dfs(pegs, path + [mv])
            if res is not None:
                return res
            pegs.remove(dst)
            pegs.add(mid)
            pegs.add(src)
        return None

    return dfs(set(start_pegs), [])
