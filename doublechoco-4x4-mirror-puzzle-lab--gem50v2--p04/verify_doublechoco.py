#!/usr/bin/env python3
PUZZLES = {
    "DC-1": {
        "gray": [[1,1,0,0],[1,1,1,0],[1,0,0,0],[1,1,0,0]],
        "clues": [[3,0,0,0],[0,2,0,3],[3,0,2,0],[0,0,0,3]],
    },
    "DC-2": {
        "gray": [[1,1,0,0],[1,1,0,0],[1,0,1,1],[1,0,0,0]],
        "clues": [[4,0,0,4],[0,0,0,0],[2,0,2,0],[0,2,0,2]],
    },
}

def canon(cells):
    pts = list(cells); forms = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                t = [(sy*c, sx*r) if swap else (sx*r, sy*c) for r, c in pts]
                mr = min(p[0] for p in t); mc = min(p[1] for p in t)
                forms.append(tuple(sorted((p[0]-mr, p[1]-mc) for p in t)))
    return min(forms)

def is_connected(cells):
    if not cells: return False
    s = set(cells); q = [next(iter(s))]; vis = {q[0]}
    while q:
        r, c = q.pop()
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nb = (r+dr, c+dc)
            if nb in s and nb not in vis:
                vis.add(nb); q.append(nb)
    return len(vis) == len(s)

def solve(gray, clues):
    seen = set(); queue = [1 << i for i in range(16)]
    for m in queue: seen.add(m)
    valid = []
    idx = 0
    while idx < len(queue):
        m = queue[idx]; idx += 1
        bc = m.bit_count()
        if bc in (2, 4, 6, 8):
            cur = [(i//4, i%4) for i in range(16) if (m >> i) & 1]
            g = [p for p in cur if gray[p[0]][p[1]] == 1]
            w = [p for p in cur if gray[p[0]][p[1]] == 0]
            if len(g) == len(w) and is_connected(g) and is_connected(w) and canon(g) == canon(w):
                if all(clues[r][c] == 0 or clues[r][c] == len(g) for r, c in cur):
                    valid.append(m)
        if bc < 8:
            for i in range(16):
                if (m >> i) & 1:
                    r, c = i//4, i%4
                    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                        nr, nc = r+dr, c+dc
                        if 0 <= nr < 4 and 0 <= nc < 4:
                            ni = nr*4 + nc
                            if not ((m >> ni) & 1):
                                nm = m | (1 << ni)
                                if nm not in seen:
                                    seen.add(nm); queue.append(nm)
    by_bit = [[] for _ in range(16)]
    for m in valid:
        by_bit[(m & -m).bit_length() - 1].append(m)
    sols = []
    def bt(used, chosen):
        if used == 0xFFFF:
            sols.append(tuple(sorted(chosen))); return
        if len(sols) > 2: return
        rem = (~used) & 0xFFFF
        lsb = (rem & -rem).bit_length() - 1
        for m in by_bit[lsb]:
            if (m & used) == 0: bt(used | m, chosen + [m])
    bt(0, [])
    return sols

if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = solve(pz["gray"], pz["clues"])
        print(f"{name}: SOLUTIONS={len(sols)} regions={len(sols[0]) if sols else 0}")
        assert len(sols) == 1
    print("PASS: All Double Choco 4x4 puzzles verified unique.")
