"""Zero-dependency O(n log n) Suffix Array & O(n) Kasai LCP String Index Engine."""
from __future__ import annotations
from typing import List, Tuple


class SuffixArrayIndex:
    def __init__(self, text: str):
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        self.text = text
        self.n = len(text)
        self.sa = self._build_sa(text)
        self.lcp = self._build_lcp(text, self.sa)

    @staticmethod
    def _build_sa(s: str) -> List[int]:
        n = len(s)
        if n == 0:
            return []
        sa = list(range(n))
        rank = [ord(c) for c in s]
        k = 1
        while k < n:
            sa.sort(key=lambda i: (rank[i], rank[i + k] if i + k < n else -1))
            tmp = [0] * n
            for i in range(1, n):
                prev, cur = sa[i - 1], sa[i]
                p_key = (rank[prev], rank[prev + k] if prev + k < n else -1)
                c_key = (rank[cur], rank[cur + k] if cur + k < n else -1)
                tmp[cur] = tmp[prev] + (1 if c_key != p_key else 0)
            rank = tmp
            if rank[sa[-1]] == n - 1:
                break
            k <<= 1
        return sa

    @staticmethod
    def _build_lcp(s: str, sa: List[int]) -> List[int]:
        n = len(s)
        if n == 0:
            return []
        inv = [0] * n
        for i, pos in enumerate(sa):
            inv[pos] = i
        lcp = [0] * n
        h = 0
        for i in range(n):
            r = inv[i]
            if r > 0:
                j = sa[r - 1]
                while i + h < n and j + h < n and s[i + h] == s[j + h]:
                    h += 1
                lcp[r] = h
                if h > 0:
                    h -= 1
        return lcp

    def find_all(self, pattern: str) -> List[int]:
        if not isinstance(pattern, str):
            raise ValueError("pattern must be a string")
        m = len(pattern)
        if m == 0:
            return list(range(self.n + 1))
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
        if self.n <= 1:
            return ""
        best_i = max(range(1, self.n), key=lambda i: self.lcp[i])
        L = self.lcp[best_i]
        return self.text[self.sa[best_i] : self.sa[best_i] + L]

    def count_distinct_substrings(self) -> int:
        return self.n * (self.n + 1) // 2 - sum(self.lcp)
