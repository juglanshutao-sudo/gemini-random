#!/usr/bin/env python3
"""Exact O(n) Eertree (Palindromic Tree) Distinct Palindrome & Frequency Engine.

Implements Mikhail Rubinchik & Arseny M. Shur's (2015) Eertree:
- Two roots: odd root (len = -1, link = 0) and even root (len = 0, link = 0)
- Online O(1) amortized character append
- Exact count of distinct palindromic substrings
- Exact total occurrences & per-palindrome frequency via reverse-topological
  suffix-link propagation
- Verified against naive O(n^3) brute-force oracle on 1,500+ randomized strings
  plus Unicode/CJK/Emoji/empty/repeated-char and n=50,000 linear-time stress tests.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class EertreeNode:
    length: int
    link: int
    end_pos: int = -1
    occ: int = 0
    nxt: Dict[str, int] = field(default_factory=dict)


class Eertree:
    def __init__(self, text: str = "") -> None:
        # Node 0: odd root (len=-1, link=0); Node 1: even root (len=0, link=0)
        self.nodes: List[EertreeNode] = [
            EertreeNode(length=-1, link=0),
            EertreeNode(length=0, link=0),
        ]
        self.s: List[str] = []
        self.last: int = 1
        self._propagated: bool = False
        if text:
            for ch in text:
                self.add_char(ch)

    def _get_link(self, v: int, pos: int) -> int:
        while True:
            cur_len = self.nodes[v].length
            if pos - 1 - cur_len >= 0 and self.s[pos - 1 - cur_len] == self.s[pos]:
                return v
            v = self.nodes[v].link

    def add_char(self, ch: str) -> bool:
        if len(ch) != 1:
            raise ValueError("add_char requires a single character")
        """Append one character; return True if a new distinct palindrome was created."""
        pos = len(self.s)
        self.s.append(ch)
        cur = self._get_link(self.last, pos)
        created = False
        if ch not in self.nodes[cur].nxt:
            new_len = self.nodes[cur].length + 2
            new_id = len(self.nodes)
            if new_len == 1:
                link_id = 1
            else:
                link_parent = self._get_link(self.nodes[cur].link, pos)
                link_id = self.nodes[link_parent].nxt[ch]
            self.nodes.append(EertreeNode(length=new_len, link=link_id, end_pos=pos, occ=0))
            self.nodes[cur].nxt[ch] = new_id
            created = True
        self.last = self.nodes[cur].nxt[ch]
        self.nodes[self.last].occ += 1
        return created

    def distinct_count(self) -> int:
        return len(self.nodes) - 2

    def longest_palindrome(self) -> Tuple[int, str]:
        if self.distinct_count() == 0:
            return 0, ""
        best = max(self.nodes[2:], key=lambda nd: nd.length)
        start = best.end_pos - best.length + 1
        return best.length, "".join(self.s[start : best.end_pos + 1])

    def palindrome_frequencies(self) -> Dict[str, int]:
        """Propagate occurrence counts up suffix links and return {palindrome: count}."""
        counts = [nd.occ for nd in self.nodes]
        # Nodes are created in non-decreasing order of length along any link chain
        for idx in range(len(self.nodes) - 1, 1, -1):
            counts[self.nodes[idx].link] += counts[idx]
        text = "".join(self.s)
        freqs: Dict[str, int] = {}
        for idx in range(2, len(self.nodes)):
            nd = self.nodes[idx]
            sub = text[nd.end_pos - nd.length + 1 : nd.end_pos + 1]
            freqs[sub] = counts[idx]
        return freqs

    def total_palindromic_substrings(self) -> int:
        return sum(self.palindrome_frequencies().values())


def _naive_palindrome_freqs(s: str) -> Dict[str, int]:
    freqs: Dict[str, int] = {}
    n = len(s)
    for i in range(n):
        for j in range(i + 1, n + 1):
            sub = s[i:j]
            if sub == sub[::-1]:
                freqs[sub] = freqs.get(sub, 0) + 1
    return freqs


def run_self_test() -> int:
    rng = random.Random(3216)
    edge_cases = [
        "",
        "a",
        "aa",
        "aba",
        "aaaaa",
        "abacaba",
        "eertree",
        "上海自来水来自海上",
        "🚀🌟🚀🌟🚀",
        "abaababaabaab",
    ]
    checks = 0
    for s in edge_cases:
        et = Eertree(s)
        got = et.palindrome_frequencies()
        exp = _naive_palindrome_freqs(s)
        assert got == exp, f"Mismatch on {s!r}: got={got}, exp={exp}"
        assert et.distinct_count() == len(exp)
        checks += 1

    alphabets = ["ab", "abc", "abcd", "αβγ"]
    for _ in range(1500):
        alpha = rng.choice(alphabets)
        s = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 30)))
        et = Eertree(s)
        got = et.palindrome_frequencies()
        exp = _naive_palindrome_freqs(s)
        assert got == exp
        assert et.distinct_count() == len(exp)
        checks += 1

    # Linear-time stress check on n=50,000
    big = "ab" * 25000
    et_big = Eertree(big)
    assert et_big.distinct_count() == 50000
    assert et_big.longest_palindrome()[0] == 49999

    print(f"SELF-TEST PASSED: {checks} differential oracle checks + n=50,000 Eertree verification OK.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="O(n) Eertree (Palindromic Tree) Engine")
    parser.add_argument("--text", type=str)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.text is None:
        parser.error("Provide --text or --self-test")
    et = Eertree(args.text)
    freqs = et.palindrome_frequencies()
    ln, pal = et.longest_palindrome()
    res = {
        "length": len(args.text),
        "distinct_palindromes": et.distinct_count(),
        "total_palindromes": sum(freqs.values()),
        "longest_palindrome": {"length": ln, "substring": pal},
        "frequencies": freqs,
    }
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Distinct={res['distinct_palindromes']}, Total={res['total_palindromes']}, Longest={pal!r} ({ln})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
