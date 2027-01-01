#!/usr/bin/env python3
"""
Exhaustive verifier for 4x4 Pencils puzzles.
Rules: Partition the 4x4 grid into disjoint pencils. Each pencil has:
  - A rectangular body of area A >= 1 (containing at most one number clue equal to A),
  - A straight 1-cell-wide lead of length A extending orthogonally from one cell adjacent to the body,
    starting at a tip-direction clue cell pointing away from the body (direction U/D/L/R).
  - Every cell in the 4x4 grid belongs to exactly one pencil (either body or lead).
"""

DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

def all_pencils_4x4():
    pencils = []
    # Enumerate all rectangles (r0,c0,r1,c1) with area A in {1,2,3}
    for r0 in range(4):
        for r1 in range(r0, 4):
            for c0 in range(4):
                for c1 in range(c0, 4):
                    A = (r1 - r0 + 1) * (c1 - c0 + 1)
                    if A > 3:
                        continue
                    body = frozenset(r * 4 + c for r in range(r0, r1 + 1) for c in range(c0, c1 + 1))
                    # Tip starts adjacent to one of the 4 sides and extends A cells in that outward direction
                    starts = []
                    for c in range(c0, c1 + 1):
                        starts.append((r0 - 1, c, "U"))
                        starts.append((r1 + 1, c, "D"))
                    for r in range(r0, r1 + 1):
                        starts.append((r, c0 - 1, "L"))
                        starts.append((r, c1 + 1, "R"))
                    for sr, sc, dch in starts:
                        dr, dc = DIRS[dch]
                        lead = []
                        ok = True
                        for k in range(A):
                            nr, nc = sr + dr * k, sc + dc * k
                            if not (0 <= nr < 4 and 0 <= nc < 4):
                                ok = False; break
                            lead.append(nr * 4 + nc)
                        if ok:
                            lead_set = frozenset(lead)
                            pencils.append((body, lead_set, lead[0], dch, A, body | lead_set))
    return pencils


def solve_pencils(num_clues, tip_clues):
    all_p = all_pencils_4x4()
    # Filter valid pencils matching clues
    valid = []
    for body, lead, tip_cell, dch, A, cells in all_p:
        # Must match tip clue if tip_cell is a tip clue, and no other cell in pencil can be a tip clue
        if tip_cell not in tip_clues or tip_clues[tip_cell] != dch:
            continue
        if any(tc in cells and tc != tip_cell for tc in tip_clues):
            continue
        # Number clues inside body must equal A, and no number clues in lead
        if any(nc in lead for nc in num_clues):
            continue
        body_nums = [num_clues[nc] for nc in num_clues if nc in body]
        if len(body_nums) > 1 or (body_nums and body_nums[0] != A):
            continue
        valid.append((body, lead, tip_cell, dch, A, cells))

    # Index by tip_cell (every tip clue must be used by exactly one pencil!)
    tips_list = sorted(tip_clues.keys())
    by_tip = {tc: [p for p in valid if p[2] == tc] for tc in tips_list}
    sols = []

    def bt(idx, used, chosen):
        if idx == len(tips_list):
            if len(used) == 16:
                sols.append(list(chosen))
            return
        for p in by_tip[tips_list[idx]]:
            if not (used & p[5]):
                chosen.append(p)
                bt(idx + 1, used | p[5], chosen)
                chosen.pop()

    bt(0, frozenset(), [])
    return sols


# Two clean 4x4 Pencils puzzles (4 pencils of body area 2 + lead length 2 = 4 cells each):
# PC-1: horizontal/vertical interlocking pencils
# PC-2: vertical/asymmetric 4-pencil partition (all 4 pencils have area 2)
PUZZLES = [
    ("PC-1", {0: 2, 7: 2, 8: 2, 15: 2}, {2: "R", 5: "L", 10: "R", 13: "L"}),
    ("PC-2", {0: 2, 2: 2, 13: 2, 15: 2}, {8: "D", 9: "U", 6: "D", 7: "U"}),
]

def main():
    for pid, nums, tips in PUZZLES:
        sols = solve_pencils(nums, tips)
        print(f"{pid}: SOLUTIONS={len(sols)}")
        if sols:
            for b, l, tc, d, A, _ in sols[0]:
                print(f"  tip={tc}({d}) A={A} body={sorted(b)} lead={sorted(l)}")
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
    print("PENCILS VERIFIER PASS")

if __name__ == "__main__":
    main()
