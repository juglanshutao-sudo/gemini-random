#!/usr/bin/env python3
"""Exact verifier for 4x4 Nagenawa puzzles (NG-1, NG-2)."""
import json

PUZZLES = {
    "NG-1": {
        "regions": [[0, 1, 4], [2, 3], [5, 6, 9], [7, 11, 15], [8, 12, 13], [10, 14]],
        "clues": [3, 1, 3, 2, 1, 1],
    },
    "NG-2": {
        "regions": [[0, 4], [1, 2, 5], [3, 7, 6], [8, 9, 12], [10, 11], [13, 14, 15]],
        "clues": [2, 3, 1, 2, 2, 3],
    },
}

def enumerate_all_loops():
    configs = []
    def bt(r, prev_v, h_list, v_list):
        if r == 4:
            if any(h_list) or any(v_list):
                configs.append((tuple(h_list), tuple(v_list)))
            return
        for hmask in range(8):
            need_down = 0
            for c in range(4):
                deg = ((prev_v >> c) & 1)
                if c > 0 and ((hmask >> (c - 1)) & 1): deg += 1
                if c < 3 and ((hmask >> c) & 1): deg += 1
                if deg % 2 == 1:
                    need_down |= (1 << c)
            if r == 3:
                if need_down == 0:
                    bt(4, 0, h_list + [hmask], v_list)
            else:
                bt(r + 1, need_down, h_list + [hmask], v_list + [need_down])
    bt(0, 0, [], [])
    return configs

def solve(puzzle):
    all_cfgs = enumerate_all_loops()
    sols = []
    for h_list, v_list in all_cfgs:
        vis = 0
        crossings = 0
        for r in range(4):
            for c in range(4):
                deg = 0
                if r > 0 and ((v_list[r-1] >> c) & 1): deg += 1
                if r < 3 and ((v_list[r] >> c) & 1): deg += 1
                if c > 0 and ((h_list[r] >> (c-1)) & 1): deg += 1
                if c < 3 and ((h_list[r] >> c) & 1): deg += 1
                if deg > 0: vis |= (1 << (r*4 + c))
                if deg == 4: crossings += 1
        ok = True
        for reg, cl in zip(puzzle["regions"], puzzle["clues"]):
            cnt = sum(1 for cell in reg if (vis >> cell) & 1)
            if cnt != cl:
                ok = False
                break
        if ok:
            sols.append({"h": list(h_list), "v": list(v_list), "visited": bin(vis).count("1"), "crossings": crossings})
    return sols

if __name__ == "__main__":
    for pid, puz in PUZZLES.items():
        sols = solve(puz)
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
        print(f"{pid}: SOLUTIONS={len(sols)} visited={sols[0]['visited']} crossings={sols[0]['crossings']} h={sols[0]['h']} v={sols[0]['v']}")
