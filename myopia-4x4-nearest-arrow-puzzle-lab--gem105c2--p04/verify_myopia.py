from collections import deque

PUZZLES = {
    "MYOPIA-1": ({2:"DR", 11:"D", 12:"UR", 13:"U"}, [0,3,6,9,15]),
    "MYOPIA-2": ({2:"DL", 4:"D", 13:"R", 15:"L"}, [1,6,8,14]),
}

def nearest_dirs(mask, idx):
    r, c = divmod(idx, 4)
    best, res = 99, []
    for name, dr, dc in [("U",-1,0),("D",1,0),("L",0,-1),("R",0,1)]:
        d = 1; nr, nc = r+dr, c+dc
        while 0 <= nr < 4 and 0 <= nc < 4:
            if (mask >> (nr*4+nc)) & 1:
                if d < best: best, res = d, [name]
                elif d == best: res.append(name)
                break
            d += 1; nr += dr; nc += dc
    return "".join(sorted(res))

def whites_connected(mask):
    whites = [i for i in range(16) if not ((mask >> i) & 1)]
    if not whites: return False
    vis = {whites[0]}; q = deque([whites[0]])
    while q:
        cur = q.popleft(); r, c = divmod(cur, 4)
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                ni = nr*4+nc
                if not ((mask >> ni) & 1) and ni not in vis:
                    vis.add(ni); q.append(ni)
    return len(vis) == len(whites)

def verify():
    for name, (clues, expected_black) in PUZZLES.items():
        sols = []
        for mask in range(1 << 16):
            if any((mask >> i) & 1 for i in clues): continue
            if not whites_connected(mask): continue
            if all(nearest_dirs(mask, i) == "".join(sorted(v)) for i, v in clues.items()):
                sols.append([i for i in range(16) if (mask >> i) & 1])
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        assert sols[0] == expected_black, (sols[0], expected_black)
    print("P04 Myopia exact 2^16 uniqueness verification PASSED")

if __name__ == "__main__":
    verify()
