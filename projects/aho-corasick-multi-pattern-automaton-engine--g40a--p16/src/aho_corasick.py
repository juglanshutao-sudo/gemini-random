"""Aho-Corasick Failure-Link Multi-Pattern String Matching Automaton Engine."""
from __future__ import annotations
from collections import deque
from typing import Dict, List, Tuple


class AhoCorasick:
    def __init__(self, patterns: List[str]):
        self.goto: List[Dict[str, int]] = [{}]
        self.fail: List[int] = [0]
        self.out: List[List[str]] = [[]]
        for pat in patterns:
            if not isinstance(pat, str) or not pat:
                raise ValueError("patterns must be non-empty strings")
            state = 0
            for ch in pat:
                nxt = self.goto[state].get(ch)
                if nxt is None:
                    nxt = len(self.goto)
                    self.goto[state][ch] = nxt
                    self.goto.append({})
                    self.fail.append(0)
                    self.out.append([])
                state = nxt
            if pat not in self.out[state]:
                self.out[state].append(pat)
        self._build_fail_links()

    def _build_fail_links(self) -> None:
        q: deque[int] = deque()
        for ch, s in self.goto[0].items():
            self.fail[s] = 0
            q.append(s)
        while q:
            r = q.popleft()
            for ch, s in self.goto[r].items():
                q.append(s)
                state = self.fail[r]
                while state != 0 and ch not in self.goto[state]:
                    state = self.fail[state]
                self.fail[s] = self.goto[state].get(ch, 0)
                if self.out[self.fail[s]]:
                    self.out[s] = self.out[s] + self.out[self.fail[s]]

    def find_all(self, text: str) -> List[Tuple[int, int, str]]:
        """Return all (start, end, pattern) matches including overlaps."""
        if not isinstance(text, str):
            raise TypeError("text must be str")
        state = 0
        hits: List[Tuple[int, int, str]] = []
        for idx, ch in enumerate(text):
            while state != 0 and ch not in self.goto[state]:
                state = self.fail[state]
            state = self.goto[state].get(ch, 0)
            for pat in self.out[state]:
                hits.append((idx - len(pat) + 1, idx + 1, pat))
        return hits

    def find_non_overlapping(self, text: str) -> List[Tuple[int, int, str]]:
        """Leftmost-longest non-overlapping selection."""
        hits = sorted(self.find_all(text), key=lambda m: (m[0], -(m[1] - m[0])))
        res: List[Tuple[int, int, str]] = []
        last_end = 0
        for s, e, p in hits:
            if s >= last_end:
                res.append((s, e, p))
                last_end = e
        return res
