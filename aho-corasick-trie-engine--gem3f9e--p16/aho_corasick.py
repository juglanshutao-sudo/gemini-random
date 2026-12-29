#!/usr/bin/env python3
"""From-Scratch Aho-Corasick Multi-Pattern Automaton Engine with Failure & Dictionary Suffix Links."""
import argparse
import json
import random
import sys
import time
from collections import deque
from typing import Dict, List, Optional, Tuple


class ACNode:
    __slots__ = ("children", "fail", "dict_link", "output")

    def __init__(self):
        self.children: Dict[str, "ACNode"] = {}
        self.fail: Optional["ACNode"] = None
        self.dict_link: Optional["ACNode"] = None
        self.output: Optional[str] = None


class AhoCorasick:
    """Linear-time O(N + M + Z) multi-pattern string matcher supporting overlapping & Unicode patterns."""

    def __init__(self, patterns: List[str]):
        self.root = ACNode()
        self._built = False
        for p in patterns:
            if p:
                self._insert(p)
        self._build()

    def _insert(self, pattern: str):
        cur = self.root
        for ch in pattern:
            nxt = cur.children.get(ch)
            if nxt is None:
                nxt = ACNode()
                cur.children[ch] = nxt
            cur = nxt
        cur.output = pattern

    def _build(self):
        q = deque()
        self.root.fail = self.root
        for child in self.root.children.values():
            child.fail = self.root
            child.dict_link = None
            q.append(child)

        while q:
            cur = q.popleft()
            for ch, nxt in cur.children.items():
                f = cur.fail
                while f is not self.root and ch not in f.children:
                    f = f.fail
                nxt.fail = f.children[ch] if ch in f.children else self.root
                nxt.dict_link = nxt.fail if nxt.fail.output is not None else nxt.fail.dict_link
                q.append(nxt)
        self._built = True

    def find_all(self, text: str) -> List[Tuple[int, int, str]]:
        """Return all (start, end, pattern) matches in text, including overlapping patterns."""
        matches: List[Tuple[int, int, str]] = []
        cur = self.root
        for idx, ch in enumerate(text):
            while cur is not self.root and ch not in cur.children:
                cur = cur.fail
            if ch in cur.children:
                cur = cur.children[ch]
            if cur.output is not None:
                p = cur.output
                matches.append((idx - len(p) + 1, idx + 1, p))
            dl = cur.dict_link
            while dl is not None:
                p = dl.output
                matches.append((idx - len(p) + 1, idx + 1, p))
                dl = dl.dict_link
        return matches

    def redact_longest(self, text: str, replacement: str = "[REDACTED]") -> str:
        """Leftmost-longest non-overlapping redaction using automaton matches."""
        raw = self.find_all(text)
        if not raw:
            return text
        # Sort by start asc, length desc
        raw.sort(key=lambda m: (m[0], -(m[1] - m[0])))
        out = []
        cursor = 0
        for s, e, _ in raw:
            if s >= cursor:
                out.append(text[cursor:s])
                out.append(replacement)
                cursor = e
        out.append(text[cursor:])
        return "".join(out)


def _naive_find_all(text: str, patterns: List[str]) -> List[Tuple[int, int, str]]:
    res = []
    for p in set(patterns):
        if not p:
            continue
        start = 0
        while True:
            pos = text.find(p, start)
            if pos == -1:
                break
            res.append((pos, pos + len(p), p))
            start = pos + 1
    return sorted(res)


def run_self_tests() -> int:
    # 1. Classic overlapping + Unicode test
    pats = ["he", "she", "his", "hers", "東京", "東京都"]
    ac = AhoCorasick(pats)
    txt = "ushers in 東京都 and his she"
    assert sorted(ac.find_all(txt)) == _naive_find_all(txt, pats)
    assert ac.redact_longest("welcome to 東京都!", "*") == "welcome to *!"

    # 2. Randomized fuzz test against naive search (200 trials)
    rng = random.Random(2026)
    alphabet = "abcdαβ"
    for _ in range(200):
        ps = ["".join(rng.choices(alphabet, k=rng.randint(1, 6))) for _ in range(rng.randint(1, 15))]
        t = "".join(rng.choices(alphabet, k=rng.randint(0, 80)))
        got = sorted(AhoCorasick(ps).find_all(t))
        exp = _naive_find_all(t, ps)
        assert got == exp, f"Mismatch on {ps} in {t}"

    # 3. Throughput benchmark: 200 patterns over 100KB text
    bench_pats = [f"tok_{i:03d}_xyz" for i in range(200)]
    haystack = ("abcdefg " * 12000) + " tok_042_xyz " + ("1234567 " * 500) + " tok_199_xyz"
    t0 = time.perf_counter()
    ac_b = AhoCorasick(bench_pats)
    res_ac = ac_b.find_all(haystack)
    ac_ms = (time.perf_counter() - t0) * 1000

    t1 = time.perf_counter()
    res_naive = _naive_find_all(haystack, bench_pats)
    naive_ms = (time.perf_counter() - t1) * 1000
    assert sorted(res_ac) == res_naive

    print(json.dumps({
        "fuzz_trials": 200,
        "unicode_overlapping": "PASS",
        "bench_200_patterns_100kb_ac_ms": round(ac_ms, 2),
        "bench_200_patterns_100kb_naive_ms": round(naive_ms, 2),
        "matches_found": len(res_ac),
        "status": "PASS",
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Aho-Corasick multi-pattern automaton engine.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    return run_self_tests()


if __name__ == "__main__":
    sys.exit(main())
