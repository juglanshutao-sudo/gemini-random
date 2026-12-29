#!/usr/bin/env python3
"""From-Scratch O(n log n) Prefix-Doubling (Counting Sort) Suffix Array + Kasai O(n) LCP Engine (V3)."""
import argparse
import json
import random
import sys
import time
from typing import List


class SuffixArrayEngine:
    """Builds Suffix Array in O(n log n) via two-pass counting sort and LCP via Kasai's O(n) algorithm."""

    def __init__(self, text: str):
        self.text = text
        self.n = len(text)
        self.sa: List[int] = self._build_sa(text)
        self.lcp: List[int] = self._build_lcp(text, self.sa)

    @staticmethod
    def _build_sa(s: str) -> List[int]:
        n = len(s)
        if n == 0:
            return []
        if n == 1:
            return [0]

        # Compress initial characters to dense ranks 0..m-1
        chars = sorted(set(s))
        cmap = {c: i for i, c in enumerate(chars)}
        rank = [cmap[c] for c in s]
        m = len(chars)
        sa = list(range(n))

        # Initial counting sort on single characters
        cnt = [0] * m
        for r in rank:
            cnt[r] += 1
        for i in range(1, m):
            cnt[i] += cnt[i - 1]
        for i in range(n - 1, -1, -1):
            r = rank[i]
            cnt[r] -= 1
            sa[cnt[r]] = i

        tmp = [0] * n
        sa2 = [0] * n
        k = 1
        while k < n:
            # Sort by second key (rank[i + k], with -1 for i + k >= n placed first)
            p = 0
            for i in range(n - k, n):
                sa2[p] = i
                p += 1
            for i in sa:
                if i >= k:
                    sa2[p] = i - k
                    p += 1

            # Stable counting sort by first key (rank[sa2[i]])
            cnt = [0] * m
            for i in sa2:
                cnt[rank[i]] += 1
            for i in range(1, m):
                cnt[i] += cnt[i - 1]
            for i in range(n - 1, -1, -1):
                idx = sa2[i]
                r = rank[idx]
                cnt[r] -= 1
                sa[cnt[r]] = idx

            # Re-assign equivalence classes
            tmp[sa[0]] = 0
            classes = 1
            for i in range(1, n):
                prev, cur = sa[i - 1], sa[i]
                r1_prev = rank[prev]
                r1_cur = rank[cur]
                r2_prev = rank[prev + k] if prev + k < n else -1
                r2_cur = rank[cur + k] if cur + k < n else -1
                if r1_prev != r1_cur or r2_prev != r2_cur:
                    classes += 1
                tmp[cur] = classes - 1
            rank, tmp = tmp, rank
            m = classes
            if m == n:
                break
            k <<= 1
        return sa

    @staticmethod
    def _build_lcp(s: str, sa: List[int]) -> List[int]:
        n = len(s)
        if n <= 1:
            return []
        inv = [0] * n
        for i, pos in enumerate(sa):
            inv[pos] = i
        lcp = [0] * (n - 1)
        h = 0
        for i in range(n):
            r = inv[i]
            if r == n - 1:
                h = 0
                continue
            j = sa[r + 1]
            while i + h < n and j + h < n and s[i + h] == s[j + h]:
                h += 1
            lcp[r] = h
            if h > 0:
                h -= 1
        return lcp

    def find_all(self, pattern: str) -> List[int]:
        if not pattern or self.n == 0:
            return []
        m = len(pattern)
        lo, hi = 0, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.text[self.sa[mid] : self.sa[mid] + m] < pattern:
                lo = mid + 1
            else:
                hi = mid
        left = lo
        lo, hi = left, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.text[self.sa[mid] : self.sa[mid] + m] <= pattern:
                lo = mid + 1
            else:
                hi = mid
        return sorted(self.sa[left:lo])

    def longest_repeated_substring(self) -> str:
        if not self.lcp:
            return ""
        best_idx = max(range(len(self.lcp)), key=lambda i: self.lcp[i])
        best_len = self.lcp[best_idx]
        if best_len == 0:
            return ""
        pos = self.sa[best_idx]
        return self.text[pos : pos + best_len]

    def count_distinct_substrings(self) -> int:
        return self.n * (self.n + 1) // 2 - sum(self.lcp)


def run_self_tests() -> int:
    rng = random.Random(20261230)
    for _ in range(200):
        n = rng.randint(0, 60)
        alpha = rng.choice(["ab", "abcd", "aaa", "banana$"])
        s = "".join(rng.choice(alpha) for _ in range(n))
        eng = SuffixArrayEngine(s)
        naive_sa = sorted(range(n), key=lambda i: s[i:])
        assert eng.sa == naive_sa, f"SA mismatch on {s!r}"
        naive_lcp = []
        for i in range(max(0, n - 1)):
            a, b = s[naive_sa[i]:], s[naive_sa[i + 1]:]
            k = 0
            while k < len(a) and k < len(b) and a[k] == b[k]:
                k += 1
            naive_lcp.append(k)
        assert eng.lcp == naive_lcp, f"LCP mismatch on {s!r}"
        if n > 0:
            i = rng.randint(0, n - 1)
            j = rng.randint(i + 1, min(n, i + 6))
            pat = s[i:j]
            expected = [idx for idx in range(n) if s.startswith(pat, idx)]
            assert eng.find_all(pat) == expected
            distinct = len({s[a:b] for a in range(n) for b in range(a + 1, n + 1)})
            assert eng.count_distinct_substrings() == distinct

    e_uni = SuffixArrayEngine("香蕉香蕉皮")
    assert e_uni.longest_repeated_substring() == "香蕉"
    assert e_uni.find_all("香蕉") == [0, 2]
    assert SuffixArrayEngine("").count_distinct_substrings() == 0

    dna = "".join(rng.choice("ACGT") for _ in range(50000))
    t0 = time.perf_counter()
    eng_dna = SuffixArrayEngine(dna)
    build_ms = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    hits = [len(eng_dna.find_all(q)) for q in ["ACGTAC", "TTTTAA", "GCGCGC", "CAGTAG"]]
    query_ms = (time.perf_counter() - t1) * 1000.0
    print(json.dumps({
        "fuzz_trials": 200,
        "unicode_edge_cases": "PASS",
        "bench_50kb_dna_build_ms": round(build_ms, 2),
        "bench_4_queries_ms": round(query_ms, 2),
        "bench_hits": hits,
        "status": "PASS",
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="O(n log n) Suffix Array + Kasai LCP Engine CLI.")
    ap.add_argument("--text", help="Input string")
    ap.add_argument("--query", help="Pattern to find")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if args.text is None:
        ap.error("Provide --text or --self-test")
    eng = SuffixArrayEngine(args.text)
    out = {
        "length": eng.n,
        "longest_repeated_substring": eng.longest_repeated_substring(),
        "distinct_substrings": eng.count_distinct_substrings(),
    }
    if args.query:
        out["matches"] = eng.find_all(args.query)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
