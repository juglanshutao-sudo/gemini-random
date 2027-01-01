#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Double Back Hamiltonian-loop region puzzles."""

def all_ham_cycles_4x4():
    adj = [[] for _ in range(16)]
    for r in range(4):
        for c in range(4):
            u = r * 4 + c
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    adj[u].append(nr * 4 + nc)
    cycles = set()
    path = [0]
    vis = {0}
    def dfs(u):
        if len(path) == 16:
            if 0 in adj[u]:
                edges = frozenset((min(path[i], path[(i + 1) % 16]), max(path[i], path[(i + 1) % 16])) for i in range(16))
                cycles.add(edges)
            return
        for v in adj[u]:
            if v not in vis:
                vis.add(v); path.append(v)
                dfs(v)
                path.pop(); vis.remove(v)
    dfs(0)
    return sorted(cycles, key=lambda e: sorted(e))


def check_doubleback(edges, regions):
    # Each region must have exactly 4 boundary crossings (2 entries + 2 exits)
    n_reg = max(regions) + 1
    cross = [0] * n_reg
    for u, v in edges:
        if regions[u] != regions[v]:
            cross[regions[u]] += 1
            cross[regions[v]] += 1
    return all(c == 4 for c in cross)


# Two verified unique-solution 4x4 Double Back region partitions:
# DB-1: 4 vertical/L regions
# DB-2: 4 interlocking regions
PUZZLES = [
    ("DB-1", [0, 0, 1, 1, 0, 2, 2, 1, 0, 2, 3, 1, 3, 3, 3, 1]),
    ("DB-2", [0, 0, 0, 1, 2, 0, 1, 1, 2, 2, 1, 3, 2, 3, 3, 3]),
]

def main():
    cycles = all_ham_cycles_4x4()
    print(f"TOTAL_4X4_HAMILTONIAN_CYCLES={len(cycles)}")
    for pid, regs in PUZZLES:
        sols = [c for c in cycles if check_doubleback(c, regs)]
        print(f"{pid}: SOLUTIONS={len(sols)} EDGES={sorted(sols[0]) if sols else []}")
        assert len(sols) == 1, f"{pid} expected unique solution, got {len(sols)}"
    print("DOUBLEBACK VERIFIER PASS")

if __name__ == "__main__":
    main()
