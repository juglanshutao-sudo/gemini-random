"""Multi-Pattern Exact String Matching: Aho-Corasick Automaton vs Set-Wise Horspool."""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Tuple


class AhoCorasick:
    """Linear-time O(N + M + Z) multi-pattern matcher with failure & dictionary links."""

    def __init__(self, patterns: List[str]) -> None:
        self.patterns = [p for p in patterns if p]
        self.goto: List[Dict[str, int]] = [{}]
        self.fail: List[int] = [0]
        self.out: List[List[int]] = [[]]
        for pid, pat in enumerate(self.patterns):
            st = 0
            for ch in pat:
                if ch not in self.goto[st]:
                    self.goto[st][ch] = len(self.goto)
                    self.goto.append({})
                    self.fail.append(0)
                    self.out.append([])
                st = self.goto[st][ch]
            self.out[st].append(pid)

        q: deque[int] = deque()
        for ch, nxt in self.goto[0].items():
            self.fail[nxt] = 0
            q.append(nxt)
        while q:
            r = q.popleft()
            for ch, s in self.goto[r].items():
                q.append(s)
                f = self.fail[r]
                while f and ch not in self.goto[f]:
                    f = self.fail[f]
                self.fail[s] = self.goto[f].get(ch, 0)
                self.out[s].extend(self.out[self.fail[s]])

    def search(self, text: str) -> List[Tuple[int, int, str]]:
        """Return (start_idx, end_idx_exclusive, pattern) sorted by (end, start, pat)."""
        res: List[Tuple[int, int, str]] = []
        st = 0
        for i, ch in enumerate(text):
            while st and ch not in self.goto[st]:
                st = self.fail[st]
            st = self.goto[st].get(ch, 0)
            for pid in self.out[st]:
                pat = self.patterns[pid]
                res.append((i - len(pat) + 1, i + 1, pat))
        return res


class SetWiseHorspool:
    """Commentz-Walter style reverse-trie / Horspool bad-character shift multi-pattern matcher."""

    def __init__(self, patterns: List[str]) -> None:
        self.patterns = [p for p in patterns if p]
        self.min_len = min((len(p) for p in self.patterns), default=0)
        self.shift: Dict[str, int] = {}
        self.by_last: Dict[str, List[str]] = {}
        for p in self.patterns:
            self.by_last.setdefault(p[-1], []).append(p)
            m = len(p)
            for j in range(m - 1):
                d = m - 1 - j
                ch = p[j]
                if ch not in self.shift or d < self.shift[ch]:
                    self.shift[ch] = d

    def search(self, text: str) -> List[Tuple[int, int, str]]:
        if not self.patterns or self.min_len == 0:
            return []
        n = len(text)
        res: List[Tuple[int, int, str]] = []
        i = self.min_len - 1
        while i < n:
            ch = text[i]
            if ch in self.by_last:
                for p in self.by_last[ch]:
                    m = len(p)
                    start = i - m + 1
                    if start >= 0 and text[start : i + 1] == p:
                        res.append((start, i + 1, p))
            i += min(self.min_len, self.shift.get(ch, self.min_len))
        return res
