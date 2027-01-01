#!/usr/bin/env python3
"""P04: Slalom (Gokigen-style) 4x4 Diagonal Slash No-Loop Exhaustive Verifier (2^16 states)."""


def has_cycle_and_degrees(mask):
    parent = list(range(25))
    deg = [0] * 25

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(16):
        r, c = divmod(i, 4)
        if (mask >> i) & 1:
            u, v = r * 5 + c, (r + 1) * 5 + (c + 1)
        else:
            u, v = (r + 1) * 5 + c, r * 5 + (c + 1)
        deg[u] += 1
        deg[v] += 1
        ru, rv = find(u), find(v)
        if ru == rv:
            return True, deg
        parent[ru] = rv
    return False, deg


def solve(clues):
    sols = []
    for mask in range(1 << 16):
        cyc, deg = has_cycle_and_degrees(mask)
        if cyc:
            continue
        if all(deg[r * 5 + c] == v for (r, c), v in clues.items()):
            sols.append(mask)
    return sols


PUZZLES = {
    "SL-1": {
        (0, 0): 0, (0, 2): 1, (0, 3): 1, (1, 2): 1, (1, 4): 1, (2, 0): 1,
        (2, 3): 2, (3, 0): 1, (3, 1): 3, (3, 3): 2, (4, 1): 0, (4, 3): 0,
    },
    "SL-2": {
        (0, 0): 0, (0, 1): 1, (0, 4): 1, (1, 0): 1, (2, 2): 3, (2, 3): 3,
        (3, 2): 2, (3, 4): 2, (4, 1): 2, (4, 2): 1,
    },
}


if __name__ == "__main__":
    acyclic = sum(1 for m in range(1 << 16) if not has_cycle_and_degrees(m)[0])
    print(f"Total 4x4 acyclic slash states: {acyclic} / {1 << 16}")
    assert acyclic == 32625
    for name, clues in PUZZLES.items():
        sols = solve(clues)
        print(f"{name}: SOLUTIONS={len(sols)}, mask={sols[0]}")
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
    print("SLALOM 4x4 EXHAUSTIVE VERIFY PASS")
