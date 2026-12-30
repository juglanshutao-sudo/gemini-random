#!/usr/bin/env python3
"""Zero-dependency Aho-Corasick Multi-Pattern String Matching Automaton Engine (P16).

Implements Aho & Corasick (1975) finite-state string matching machine with BFS failure links
and true dictionary-suffix links (`dict_suffix`) for genuine O(N + M + Z) time and O(M) space
multi-pattern overlapping search (avoiding O(k^2) output-list duplication on nested patterns).
"""
from __future__ import annotations

import argparse
import json
import random
import time
from collections import deque


class _State:
    __slots__ = ("children", "fail", "dict_suffix", "terminal_pat")

    def __init__(self) -> None:
        self.children: dict[str, int] = {}
        self.fail: int = 0
        self.dict_suffix: int = 0
        self.terminal_pat: str | None = None


class AhoCorasick:
    def __init__(self, patterns: list[str]) -> None:
        self.states: list[_State] = [_State()]
        seen: set[str] = set()
        for pat in patterns:
            if not pat or pat in seen:
                continue
            seen.add(pat)
            cur = 0
            for ch in pat:
                nxt = self.states[cur].children.get(ch)
                if nxt is None:
                    nxt = len(self.states)
                    self.states.append(_State())
                    self.states[cur].children[ch] = nxt
                cur = nxt
            self.states[cur].terminal_pat = pat
        self._build_links()

    def _build_links(self) -> None:
        q: deque[int] = deque()
        states = self.states
        for nxt in states[0].children.values():
            states[nxt].fail = 0
            states[nxt].dict_suffix = 0
            q.append(nxt)
        while q:
            u = q.popleft()
            for ch, v in states[u].children.items():
                f = states[u].fail
                while f != 0 and ch not in states[f].children:
                    f = states[f].fail
                fail_state = states[f].children.get(ch, 0)
                states[v].fail = fail_state
                # True O(1) dictionary-suffix link: nearest strict suffix state that is terminal
                states[v].dict_suffix = (
                    fail_state if states[fail_state].terminal_pat is not None else states[fail_state].dict_suffix
                )
                q.append(v)

    def search(self, text: str) -> list[tuple[int, int, str]]:
        """Return list of (start_idx, end_idx_exclusive, pattern) for all overlapping matches."""
        matches: list[tuple[int, int, str]] = []
        cur = 0
        states = self.states
        for i, ch in enumerate(text):
            while cur != 0 and ch not in states[cur].children:
                cur = states[cur].fail
            cur = states[cur].children.get(ch, 0)
            end = i + 1
            st = cur
            if states[st].terminal_pat is not None:
                pat = states[st].terminal_pat
                matches.append((end - len(pat), end, pat))
            d = states[st].dict_suffix
            while d != 0:
                pat = states[d].terminal_pat
                assert pat is not None
                matches.append((end - len(pat), end, pat))
                d = states[d].dict_suffix
        return matches


def naive_search(text: str, patterns: list[str]) -> list[tuple[int, int, str]]:
    out: list[tuple[int, int, str]] = []
    for pat in set(patterns):
        if not pat:
            continue
        start = 0
        while True:
            idx = text.find(pat, start)
            if idx == -1:
                break
            out.append((idx, idx + len(pat), pat))
            start = idx + 1
    out.sort()
    return out


def self_test() -> int:
    # 1. Classic Aho-Corasick (1975) example
    pats = ["he", "she", "his", "hers"]
    ac = AhoCorasick(pats)
    got = sorted(ac.search("ushers"))
    exp = naive_search("ushers", pats)
    assert got == exp, f"Mismatch: {got} != {exp}"

    # 2. Nested prefix/suffix stress test ("a", "aa", ..., "a"*200) verifying O(M) space
    nested_pats = ["a" * k for k in range(1, 201)]
    ac_nested = AhoCorasick(nested_pats)
    assert len(ac_nested.states) == 201, f"Expected O(M)=201 states, got {len(ac_nested.states)}"
    nested_matches = ac_nested.search("a" * 200)
    assert len(nested_matches) == 200 * 201 // 2, f"Expected 20100 nested matches, got {len(nested_matches)}"

    # 3. Random fuzz equivalence (50 patterns over small alphabet {a,b,c})
    rng = random.Random(1516)
    fuzz_pats = ["".join(rng.choices("abc", k=rng.randint(2, 6))) for _ in range(50)]
    fuzz_text = "".join(rng.choices("abc", k=4000))
    ac_f = AhoCorasick(fuzz_pats)
    assert sorted(ac_f.search(fuzz_text)) == naive_search(fuzz_text, fuzz_pats)

    # 4. Throughput comparison on 400 patterns x 20,000-char text
    bench_pats = ["".join(rng.choices("abcdef", k=rng.randint(5, 9))) for _ in range(400)]
    bench_text = "".join(rng.choices("abcdef", k=20000))
    ac_b = AhoCorasick(bench_pats)
    t0 = time.perf_counter()
    m_ac = ac_b.search(bench_text)
    t_ac = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    m_nv = naive_search(bench_text, bench_pats)
    t_nv = (time.perf_counter() - t1) * 1000.0
    assert sorted(m_ac) == m_nv

    print(
        json.dumps(
            {
                "status": "PASS",
                "classic_ushers_matches": len(got),
                "nested_200_states": len(ac_nested.states),
                "nested_200_matches": len(nested_matches),
                "fuzz_patterns": 50,
                "bench_patterns": 400,
                "bench_matches": len(m_ac),
                "ac_ms": round(t_ac, 2),
                "naive_ms": round(t_nv, 2),
                "states_count": len(ac_b.states),
            },
            indent=2,
        )
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Aho-Corasick Multi-Pattern Automaton Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    return self_test()


if __name__ == "__main__":
    raise SystemExit(main())
