#!/usr/bin/env python3
"""Exhaustive verifier for Light Up (Akari) 4x4 puzzles."""
PUZZLES = [
    {
        "id": "AK-1",
        "board": [
            ".", "1", ".", ".",
            ".", ".", ".", "2",
            "2", ".", ".", ".",
            ".", ".", "1", ".",
        ],
    },
    {
        "id": "AK-2",
        "board": [
            ".", ".", "1", ".",
            ".", "2", ".", ".",
            ".", ".", "1", ".",
            ".", ".", ".", ".",
        ],
    },
]

def solve_lightup(board):
    whites = [i for i, ch in enumerate(board) if ch == "."]
    sols = []
    for mask in range(1 << len(whites)):
        bulbs = {whites[k] for k in range(len(whites)) if (mask >> k) & 1}
        lit = set(bulbs)
        ok = True
        for b in bulbs:
            r, c = divmod(b, 4)
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                while 0 <= nr < 4 and 0 <= nc < 4 and board[nr * 4 + nc] == ".":
                    idx = nr * 4 + nc
                    if idx in bulbs:
                        ok = False
                        break
                    lit.add(idx)
                    nr += dr; nc += dc
                if not ok:
                    break
            if not ok:
                break
        if not ok or len(lit) != len(whites):
            continue
        for idx, ch in enumerate(board):
            if ch in "01234":
                r, c = divmod(idx, 4)
                adj = sum(
                    1 for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                    if 0 <= r + dr < 4 and 0 <= c + dc < 4 and ((r + dr) * 4 + (c + dc)) in bulbs
                )
                if adj != int(ch):
                    ok = False
                    break
        if ok:
            sols.append(sorted(bulbs))
    return sols

if __name__ == "__main__":
    for pz in PUZZLES:
        sols = solve_lightup(pz["board"])
        assert len(sols) == 1, f"{pz['id']} not unique: {len(sols)}"
        print(f"{pz['id']}: SOLUTIONS={len(sols)} BULBS={sols[0]}")
