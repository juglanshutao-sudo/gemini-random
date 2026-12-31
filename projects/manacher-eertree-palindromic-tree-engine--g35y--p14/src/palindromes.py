"""Manacher O(N) Longest Palindrome & Eertree Automaton (V2: sentinel-collision-free)."""
from __future__ import annotations
import argparse
import json
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

_BOS = object()
_EOS = object()
_SEP = object()


def manacher_longest(s: str) -> Tuple[int, int, str]:
    """Return (start, length, substring) of the longest palindromic substring in O(N) for ANY Unicode string."""
    if not s:
        return 0, 0, ""
    t: list = [_BOS, _SEP]
    for ch in s:
        t.append(ch)
        t.append(_SEP)
    t.append(_EOS)
    n = len(t)
    p = [0] * n
    center = right = 0
    for i in range(1, n - 1):
        mirror = 2 * center - i
        if i < right:
            p[i] = min(right - i, p[mirror])
        while t[i + 1 + p[i]] == t[i - 1 - p[i]]:
            p[i] += 1
        if i + p[i] > right:
            center, right = i, i + p[i]
    max_len = max(p)
    c_idx = p.index(max_len)
    start = (c_idx - max_len) // 2
    return start, max_len, s[start : start + max_len]


@dataclass
class EertreeNode:
    length: int
    link: int
    next: Dict[str, int] = field(default_factory=dict)
    occ: int = 0
    sample_end: int = -1


class Eertree:
    def __init__(self, text: str = "") -> None:
        self.s: List[str] = []
        self.nodes: List[EertreeNode] = [
            EertreeNode(length=-1, link=0),
            EertreeNode(length=0, link=0),
        ]
        self.last = 1
        for ch in text:
            self.add_char(ch)

    def add_char(self, ch: str) -> None:
        if not isinstance(ch, str) or len(ch) != 1:
            raise ValueError("add_char expects a single character")
        pos = len(self.s)
        self.s.append(ch)
        cur = self.last
        while True:
            cur_len = self.nodes[cur].length
            if pos - 1 - cur_len >= 0 and self.s[pos - 1 - cur_len] == ch:
                break
            cur = self.nodes[cur].link
        if ch in self.nodes[cur].next:
            self.last = self.nodes[cur].next[ch]
            self.nodes[self.last].occ += 1
            return
        new_id = len(self.nodes)
        new_len = self.nodes[cur].length + 2
        if new_len == 1:
            link = 1
        else:
            cand = self.nodes[cur].link
            while True:
                clen = self.nodes[cand].length
                if pos - 1 - clen >= 0 and self.s[pos - 1 - clen] == ch:
                    break
                cand = self.nodes[cand].link
            link = self.nodes[cand].next[ch]
        self.nodes.append(EertreeNode(length=new_len, link=link, occ=1, sample_end=pos))
        self.nodes[cur].next[ch] = new_id
        self.last = new_id

    def distinct_palindromes_with_counts(self) -> Dict[str, int]:
        counts = [node.occ for node in self.nodes]
        for i in range(len(self.nodes) - 1, 1, -1):
            counts[self.nodes[i].link] += counts[i]
        joined = "".join(self.s)
        out: Dict[str, int] = {}
        for i in range(2, len(self.nodes)):
            nd = self.nodes[i]
            sub = joined[nd.sample_end - nd.length + 1 : nd.sample_end + 1]
            out[sub] = counts[i]
        return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Manacher & Eertree Palindromic Engine")
    ap.add_argument("text", nargs="?", default="abacabaabacaba")
    args = ap.parse_args()
    st, ln, sub = manacher_longest(args.text)
    et = Eertree(args.text)
    d = et.distinct_palindromes_with_counts()
    print(json.dumps({"longest": sub, "start": st, "len": ln, "distinct_count": len(d), "total_occurrences": sum(d.values())}))
