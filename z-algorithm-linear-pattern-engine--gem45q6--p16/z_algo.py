#!/usr/bin/env python3
"""Zero-dependency Gusfield Z-Algorithm linear-time pattern matching engine & benchmark."""
import random
import time

def compute_z(s: str) -> list:
    n = len(s)
    if n == 0:
        return []
    z = [0] * n
    z[0] = n
    l = r = 0
    for i in range(1, n):
        if i <= r:
            k = i - l
            if z[k] < r - i + 1:
                z[i] = z[k]
                continue
            l = i
        else:
            l = r = i
        while r < n and s[r - l] == s[r]:
            r += 1
        z[i] = r - l
        r -= 1
    return z

def find_all_z(text: str, pattern: str) -> list:
    m = len(pattern)
    if m == 0:
        return list(range(len(text) + 1))
    if m > len(text):
        return []
    # Use tuple/list sentinel-free concatenation via unique sentinel object check on list of ints
    # to guarantee correctness even if text/pattern contain arbitrary Unicode chars (including '\x00')!
    combined = [ord(c) for c in pattern] + [-1] + [ord(c) for c in text]
    n = len(combined)
    z = [0] * n
    z[0] = n
    l = r = 0
    matches = []
    for i in range(1, n):
        if i <= r:
            k = i - l
            if z[k] < r - i + 1:
                z[i] = z[k]
            else:
                l = i
                while r < n and combined[r - l] == combined[r]:
                    r += 1
                z[i] = r - l
                r -= 1
        else:
            l = r = i
            while r < n and combined[r - l] == combined[r]:
                r += 1
            z[i] = r - l
            r -= 1
        if i > m and z[i] == m:
            matches.append(i - m - 1)
    return matches

def find_all_naive(text: str, pattern: str) -> list:
    m = len(pattern)
    if m == 0:
        return list(range(len(text) + 1))
    res = []
    for i in range(len(text) - m + 1):
        ok = True
        for j in range(m):
            if text[i + j] != pattern[j]:
                ok = False
                break
        if ok:
            res.append(i)
    return res

def self_test():
    # 1. Edge cases including empty pattern, overlapping matches, and NUL byte in text/pattern
    assert find_all_z("aaaaa", "aa") == [0, 1, 2, 3]
    assert find_all_z("abc", "") == [0, 1, 2, 3]
    assert find_all_z("a\x00b\x00a\x00b", "a\x00b") == [0, 4]
    assert find_all_z("short", "longerpattern") == []
    assert compute_z("aabxaabxcaabxaabxay") == [19,1,0,0,4,1,0,0,0,8,1,0,0,5,1,0,0,1,0]
    # 2. Randomized exactness vs naive
    rng = random.Random(4501)
    for _ in range(40):
        t = "".join(rng.choice("ab") for _ in range(120))
        p = "".join(rng.choice("ab") for _ in range(rng.randint(1, 8)))
        assert find_all_z(t, p) == find_all_naive(t, p)
    # 3. Worst-case pathological benchmark: text = 'a'*40000 + 'b', pattern = 'a'*800 + 'b'
    text = "a" * 40000 + "b"
    pat = "a" * 800 + "b"
    t0 = time.perf_counter()
    rz = find_all_z(text, pat)
    tz = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    rn = find_all_naive(text, pat)
    tn = (time.perf_counter() - t0) * 1000.0
    assert rz == rn == [39200]
    speedup = tn / max(tz, 1e-6)
    print(f"Z-Algorithm --self-test PASS: n=40001 m=801 | Z={tz:.2f}ms vs Naive={tn:.2f}ms ({speedup:.1f}x speedup)")

if __name__ == "__main__":
    self_test()
