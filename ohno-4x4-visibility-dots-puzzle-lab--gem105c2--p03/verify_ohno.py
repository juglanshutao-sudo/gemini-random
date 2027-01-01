PUZZLES = {
    "OHNO-1": ({0:4, 2:5, 3:-1, 5:-1, 6:3, 8:4, 9:2, 11:-1, 12:-1, 14:4}, [0,1,2,4,6,8,9,10,14,15]),
    "OHNO-2": ({0:2, 2:-1, 4:3, 6:3, 7:-1, 8:-1, 10:3, 12:-1, 13:3, 15:1}, [0,1,4,5,6,9,10,11,13,15]),
}

def vis_count(bits, idx):
    r, c = divmod(idx, 4)
    cnt = 0
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r+dr, c+dc
        while 0 <= nr < 4 and 0 <= nc < 4:
            if (bits >> (nr*4+nc)) & 1: cnt += 1
            else: break
            nr += dr; nc += dc
    return cnt

def verify():
    for name, (clues, expected_blue) in PUZZLES.items():
        sols = []
        for mask in range(1 << 16):
            ok = True
            for i, v in clues.items():
                is_blue = (mask >> i) & 1
                if v == -1 and is_blue: ok = False; break
                if v > 0 and not is_blue: ok = False; break
            if not ok: continue
            for i in range(16):
                if (mask >> i) & 1:
                    vc = vis_count(mask, i)
                    if i in clues and clues[i] > 0:
                        if vc != clues[i]: ok = False; break
                    else:
                        if vc == 0: ok = False; break
            if ok: sols.append([i for i in range(16) if (mask >> i) & 1])
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        assert sols[0] == expected_blue, (sols[0], expected_blue)
    print("P03 Oh nO exact 2^16 uniqueness verification PASSED")

if __name__ == "__main__":
    verify()
