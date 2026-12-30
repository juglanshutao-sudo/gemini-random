#!/usr/bin/env python3
"""O(n log n) Suffix Array (counting-sort doubling) + O(n) Kasai LCP Engine."""
import random

def build_suffix_array(s: str):
    n = len(s)
    if n == 0:
        return []
    if n == 1:
        return [0]
    sa = list(range(n))
    rk = [ord(c) for c in s]
    tmp = [0] * n
    k = 1
    while k < n:
        # Sort by second key rk[i+k], then first key rk[i] using radix/counting sort
        max_r = max(rk) + 2
        # Stable sort by second key
        cnt = [0] * max_r
        for i in range(n):
            key = rk[i + k] + 1 if i + k < n else 0
            cnt[key] += 1
        for i in range(1, max_r):
            cnt[i] += cnt[i - 1]
        sa2 = [0] * n
        for i in range(n - 1, -1, -1):
            idx = sa[i]
            key = rk[idx + k] + 1 if idx + k < n else 0
            cnt[key] -= 1
            sa2[cnt[key]] = idx
        # Stable sort by first key
        cnt = [0] * max_r
        for i in range(n):
            cnt[rk[sa2[i]]] += 1
        for i in range(1, max_r):
            cnt[i] += cnt[i - 1]
        for i in range(n - 1, -1, -1):
            idx = sa2[i]
            key = rk[idx]
            cnt[key] -= 1
            sa[cnt[key]] = idx
        tmp[sa[0]] = 0
        classes = 1
        for i in range(1, n):
            a, b = sa[i - 1], sa[i]
            ra2 = rk[a + k] if a + k < n else -1
            rb2 = rk[b + k] if b + k < n else -1
            if rk[a] != rk[b] or ra2 != rb2:
                classes += 1
            tmp[b] = classes - 1
        rk, tmp = tmp, rk
        if classes == n:
            break
        k <<= 1
    return sa

def build_lcp_kasai(s: str, sa):
    n = len(s)
    if n == 0:
        return []
    rank = [0] * n
    for i, pos in enumerate(sa):
        rank[pos] = i
    lcp = [0] * n
    h = 0
    for i in range(n):
        r = rank[i]
        if r > 0:
            j = sa[r - 1]
            while i + h < n and j + h < n and s[i + h] == s[j + h]:
                h += 1
            lcp[r] = h
            if h > 0:
                h -= 1
    return lcp

def count_distinct_substrings(s: str) -> int:
    n = len(s)
    sa = build_suffix_array(s)
    lcp = build_lcp_kasai(s, sa)
    return n * (n + 1) // 2 - sum(lcp)

def longest_repeated_substring(s: str) -> str:
    if len(s) < 2:
        return ""
    sa = build_suffix_array(s)
    lcp = build_lcp_kasai(s, sa)
    best_len = max(lcp)
    if best_len == 0:
        return ""
    idx = lcp.index(best_len)
    return s[sa[idx]:sa[idx] + best_len]

def find_all_occurrences(s: str, pat: str):
    if not pat:
        return list(range(len(s) + 1))
    sa = build_suffix_array(s)
    n, m = len(s), len(pat)
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if s[sa[mid]:sa[mid] + m] < pat: lo = mid + 1
        else: hi = mid
    left = lo
    lo, hi = left, n
    while lo < hi:
        mid = (lo + hi) // 2
        if s[sa[mid]:sa[mid] + m] <= pat: lo = mid + 1
        else: hi = mid
    return sorted(sa[left:lo])

def self_test():
    rng = random.Random(3816)
    # 50 random strings vs naive oracle
    for _ in range(50):
        n = rng.randint(0, 45)
        alpha = rng.choice(["ab", "abc", "abcd", "a"])
        s = "".join(rng.choice(alpha) for _ in range(n))
        sa = build_suffix_array(s)
        expected_sa = sorted(range(n), key=lambda i: s[i:])
        assert sa == expected_sa, f"SA mismatch on {s!r}"
        lcp = build_lcp_kasai(s, sa)
        for i in range(1, n):
            a, b = s[sa[i-1]:], s[sa[i]:]
            k = 0
            while k < len(a) and k < len(b) and a[k] == b[k]: k += 1
            assert lcp[i] == k, f"LCP mismatch at {i}"
        subs = {s[i:j] for i in range(n) for j in range(i+1, n+1)}
        assert count_distinct_substrings(s) == len(subs)
    assert longest_repeated_substring("banana") == "ana"
    assert find_all_occurrences("abracadabra", "abra") == [0, 7]
    # Stress test n=20000 periodic + random
    s_big = ("abacaba" * 2858)[:20000]
    sa_big = build_suffix_array(s_big)
    lcp_big = build_lcp_kasai(s_big, sa_big)
    assert len(sa_big) == 20000 and max(lcp_big) == 20000 - 7
    print("[PASS] Suffix Array + Kasai LCP engine: 50/50 oracle + banana/abracadabra + n=20000 stress test passed")

if __name__ == "__main__":
    self_test()
