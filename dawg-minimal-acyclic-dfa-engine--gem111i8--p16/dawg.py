#!/usr/bin/env python3
"""DAWG (Minimal Acyclic Deterministic Finite Automaton) Lexicon Engine (P16 / gem111i8).

Implements Daciuk, Mihov, Watson, and Watson (2000) incremental construction of a
minimal acyclic DFA from lexicographically sorted strings, with:
- Exact membership queries (`contains`)
- Lexicographic prefix search (`prefix_search`)
- Single-char wildcard pattern search (`pattern_search`, '?' wildcard)
- Longest matching prefix (`longest_prefix`)
- Exact minimality verification (`verify_minimal`) & Trie compression ratio stats
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


class _Node:
    __slots__ = ("id", "final", "edges")

    def __init__(self, node_id: int) -> None:
        self.id: int = node_id
        self.final: bool = False
        self.edges: Dict[str, _Node] = {}

    def signature(self) -> Tuple[bool, Tuple[Tuple[str, int], ...]]:
        return (self.final, tuple((ch, child.id) for ch, child in sorted(self.edges.items())))


class DAWG:
    """Minimal Acyclic Deterministic Finite Automaton (Daciuk et al., 2000)."""

    def __init__(self) -> None:
        self._next_id = 0
        self.root = self._new_node()
        self._register: Dict[Tuple[bool, Tuple[Tuple[str, int], ...]], _Node] = {}
        self._unchecked: List[Tuple[_Node, str, _Node]] = []
        self._prev_word: Optional[str] = None
        self._finished = False
        self._word_count = 0
        self._trie_node_count = 1  # Track unminimized Trie node count for exact comparison

    def _new_node(self) -> _Node:
        n = _Node(self._next_id)
        self._next_id += 1
        return n

    def insert(self, word: str) -> None:
        """Insert a word in strictly non-decreasing lexicographical order."""
        if self._finished:
            raise RuntimeError("Cannot insert into a finalized DAWG.")
        if self._prev_word is not None:
            if word < self._prev_word:
                raise ValueError(f"Words must be inserted in sorted order: {word!r} < {self._prev_word!r}")
            if word == self._prev_word:
                return

        common_prefix = 0
        if self._prev_word is not None:
            lim = min(len(word), len(self._prev_word))
            while common_prefix < lim and word[common_prefix] == self._prev_word[common_prefix]:
                common_prefix += 1

        self._minimize(common_prefix)

        node = self._unchecked[-1][2] if self._unchecked else self.root
        for ch in word[common_prefix:]:
            nxt = self._new_node()
            self._trie_node_count += 1
            node.edges[ch] = nxt
            self._unchecked.append((node, ch, nxt))
            node = nxt

        node.final = True
        self._prev_word = word
        self._word_count += 1

    def finish(self) -> None:
        if not self._finished:
            self._minimize(0)
            self._finished = True

    def _minimize(self, down_to: int) -> None:
        while len(self._unchecked) > down_to:
            parent, ch, child = self._unchecked.pop()
            sig = child.signature()
            existing = self._register.get(sig)
            if existing is not None:
                parent.edges[ch] = existing
            else:
                self._register[sig] = child

    @classmethod
    def from_words(cls, words: Iterable[str]) -> "DAWG":
        dawg = cls()
        for w in sorted(set(words)):
            dawg.insert(w)
        dawg.finish()
        return dawg

    def __len__(self) -> int:
        return self._word_count

    def contains(self, word: str) -> bool:
        node = self.root
        for ch in word:
            nxt = node.edges.get(ch)
            if nxt is None:
                return False
            node = nxt
        return node.final

    def __contains__(self, word: str) -> bool:
        return self.contains(word)

    def longest_prefix(self, text: str) -> Optional[str]:
        node = self.root
        best: Optional[int] = 0 if node.final else None
        for idx, ch in enumerate(text, start=1):
            nxt = node.edges.get(ch)
            if nxt is None:
                break
            node = nxt
            if node.final:
                best = idx
        return text[:best] if best is not None else None

    def prefix_search(self, prefix: str, limit: Optional[int] = None) -> List[str]:
        node = self.root
        for ch in prefix:
            nxt = node.edges.get(ch)
            if nxt is None:
                return []
            node = nxt
        results: List[str] = []

        def dfs(curr: _Node, buf: List[str]) -> None:
            if limit is not None and len(results) >= limit:
                return
            if curr.final:
                results.append(prefix + "".join(buf))
                if limit is not None and len(results) >= limit:
                    return
            for ch in sorted(curr.edges.keys()):
                buf.append(ch)
                dfs(curr.edges[ch], buf)
                buf.pop()
                if limit is not None and len(results) >= limit:
                    return

        dfs(node, [])
        return results

    def pattern_search(self, pattern: str) -> List[str]:
        """Match words against pattern where '?' matches any single character."""
        results: List[str] = []

        def dfs(node: _Node, idx: int, buf: List[str]) -> None:
            if idx == len(pattern):
                if node.final:
                    results.append("".join(buf))
                return
            ch = pattern[idx]
            if ch == "?":
                for edge_ch in sorted(node.edges.keys()):
                    buf.append(edge_ch)
                    dfs(node.edges[edge_ch], idx + 1, buf)
                    buf.pop()
            else:
                nxt = node.edges.get(ch)
                if nxt is not None:
                    buf.append(ch)
                    dfs(nxt, idx + 1, buf)
                    buf.pop()

        dfs(self.root, 0, [])
        return results

    def reachable_nodes(self) -> Set[_Node]:
        visited: Set[_Node] = set()
        stack = [self.root]
        while stack:
            n = stack.pop()
            if n in visited:
                continue
            visited.add(n)
            stack.extend(n.edges.values())
        return visited

    def stats(self) -> Dict[str, object]:
        nodes = self.reachable_nodes()
        edges = sum(len(n.edges) for n in nodes)
        ratio = round(self._trie_node_count / max(1, len(nodes)), 3)
        return {
            "word_count": self._word_count,
            "dawg_nodes": len(nodes),
            "dawg_edges": edges,
            "trie_nodes": self._trie_node_count,
            "node_compression_ratio": ratio,
        }

    def verify_minimal(self) -> bool:
        """Verify no two distinct reachable states share the same Myhill-Nerode signature."""
        nodes = self.reachable_nodes()
        sigs = [n.signature() for n in nodes]
        return len(sigs) == len(set(sigs))


def run_self_test() -> None:
    rng = random.Random(20270102)
    prefixes = ["pre", "un", "re", "dis", "over", "inter", "trans", "sub", "auto", "micro"]
    roots = ["compute", "graph", "parse", "state", "match", "index", "encode", "stream", "route", "audit"]
    suffixes = ["", "s", "ed", "ing", "er", "ers", "tion", "tions", "able", "ability", "ment", "ments"]

    words = {"", "a", "at", "ate", "cat", "cats", "tap", "taps", "top", "tops"}
    for _ in range(2500):
        w = rng.choice(prefixes) + rng.choice(roots) + rng.choice(suffixes)
        words.add(w)
    # Add random synthetic words
    for _ in range(400):
        length = rng.randint(2, 10)
        words.add("".join(rng.choice("abcdef") for _ in range(length)))

    dawg = DAWG.from_words(words)
    assert len(dawg) == len(words)
    assert dawg.verify_minimal() is True, "DAWG failed minimality invariant"

    # Exact positive membership
    for w in words:
        assert w in dawg, f"Missing word {w!r}"

    # Negative membership
    for _ in range(500):
        probe = "".join(rng.choice("abcdefxyz") for _ in range(rng.randint(1, 12)))
        assert (probe in dawg) == (probe in words)

    # Prefix search exact equivalence
    for pfx in ("pre", "un", "cat", "micrograph", "zzz"):
        got = dawg.prefix_search(pfx)
        exp = sorted(w for w in words if w.startswith(pfx))
        assert got == exp, f"Prefix mismatch for {pfx!r}"

    # Pattern search
    assert dawg.pattern_search("?at?") == sorted(w for w in words if len(w) == 4 and w[1:3] == "at")
    assert dawg.longest_prefix("cats_extra") == "cats"

    # Out-of-order guard
    d2 = DAWG()
    d2.insert("beta")
    try:
        d2.insert("alpha")
        raise AssertionError("Expected ValueError for unsorted insert")
    except ValueError:
        pass

    st = dawg.stats()
    assert st["node_compression_ratio"] > 2.0, f"Expected substantial compression, got {st}"
    print(json.dumps({"self_test": "PASS", **st}, indent=2))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="DAWG Minimal Acyclic DFA Lexicon Engine.")
    parser.add_argument("--self-test", action="store_true", help="Run comprehensive fuzz & minimality tests")
    parser.add_argument("--words-file", help="Newline-separated lexicon file")
    parser.add_argument("--prefix", help="Query words starting with prefix")
    args = parser.parse_args(argv)

    if args.self_test:
        run_self_test()
        return 0
    if not args.words_file:
        parser.error("Provide --words-file or --self-test.")

    words = [line.strip() for line in Path(args.words_file).read_text(encoding="utf-8").splitlines() if line.strip()]
    dawg = DAWG.from_words(words)
    out = {"stats": dawg.stats(), "minimal": dawg.verify_minimal()}
    if args.prefix is not None:
        out["matches"] = dawg.prefix_search(args.prefix, limit=50)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
