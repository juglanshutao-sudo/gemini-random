#!/usr/bin/env python3
"""
P16: Double-Array Trie (Aoe 1989) Compact Prefix & Common-Prefix Search Engine
Batch: 20270101-gem-92p7 (gem92p7)
Uses base[] and check[] integer arrays for O(|key|) transitions with compact storage.
"""
import random
import time


class DoubleArrayTrie:
    """Static/rebuildable Double-Array Trie supporting exact, prefix, and common-prefix search."""

    def __init__(self, words=None):
        self.base = [1]       # state 0 is root
        self.check = [-1]
        self.is_end = [False]
        self.size = 0
        if words:
            self.build(words)

    def _ensure(self, idx: int):
        if idx >= len(self.base):
            need = idx - len(self.base) + 64
            self.base.extend([0] * need)
            self.check.extend([-1] * need)
            self.is_end.extend([False] * need)

    def _find_base(self, codes: list) -> int:
        # Find smallest positive b such that check[b + c] == -1 for all c in codes
        b = 1
        while True:
            self._ensure(b + codes[-1])
            if all(self.check[b + c] == -1 for c in codes):
                return b
            b += 1

    def build(self, words):
        uniq = sorted(set(words))
        self.size = len(uniq)
        self.base = [1]
        self.check = [-1]
        self.is_end = [False]
        if not uniq:
            return

        # Build pointer trie first, then pack into compact double-array via BFS
        root = {}
        END = None
        for w in uniq:
            node = root
            for ch in w:
                code = ord(ch)
                if code not in node:
                    node[code] = {}
                node = node[code]
            node[END] = True

        if END in root:
            self.is_end[0] = True
        queue = [(0, root)]
        while queue:
            state, node = queue.pop(0)
            codes = sorted(c for c in node.keys() if c is not None)
            if not codes:
                self.base[state] = 0
                continue
            b = self._find_base(codes)
            self.base[state] = b
            for c in codes:
                nxt = b + c
                self._ensure(nxt)
                self.check[nxt] = state
                child = node[c]
                if END in child:
                    self.is_end[nxt] = True
                queue.append((nxt, child))

    def contains(self, word: str) -> bool:
        state = 0
        for ch in word:
            b = self.base[state]
            if b <= 0:
                return False
            nxt = b + ord(ch)
            if nxt >= len(self.check) or self.check[nxt] != state:
                return False
            state = nxt
        return self.is_end[state]

    def common_prefix_search(self, text: str) -> list:
        res = []
        state = 0
        if self.is_end[0]:
            res.append("")
        for i, ch in enumerate(text):
            b = self.base[state]
            if b <= 0:
                break
            nxt = b + ord(ch)
            if nxt >= len(self.check) or self.check[nxt] != state:
                break
            state = nxt
            if self.is_end[state]:
                res.append(text[:i + 1])
        return res

    def starts_with(self, prefix: str) -> bool:
        state = 0
        for ch in prefix:
            b = self.base[state]
            if b <= 0:
                return False
            nxt = b + ord(ch)
            if nxt >= len(self.check) or self.check[nxt] != state:
                return False
            state = nxt
        return True

    def density(self) -> float:
        used = sum(1 for c in self.check if c != -1) + 1
        return used / max(1, len(self.check))


def self_test():
    rng = random.Random(92016)
    alpha = "abcdefghij"
    vocab = ["".join(rng.choice(alpha) for _ in range(rng.randint(1, 8))) for _ in range(600)]
    vocab_set = set(vocab)
    dat = DoubleArrayTrie(vocab)

    # 3,000 differential fuzz checks (exact + common_prefix + starts_with)
    for _ in range(1500):
        w = rng.choice(vocab)
        assert dat.contains(w), f"Missing inserted word {w}"
        cp = dat.common_prefix_search(w + "xyz")
        expected_cp = [w[:i] for i in range(1, len(w) + 1) if w[:i] in vocab_set]
        assert cp == expected_cp, f"CP mismatch: {cp} vs {expected_cp}"
    for _ in range(1500):
        q = "".join(rng.choice(alpha) for _ in range(rng.randint(1, 8)))
        assert dat.contains(q) == (q in vocab_set)
        expected_sw = any(v.startswith(q) for v in vocab_set)
        assert dat.starts_with(q) == expected_sw

    # Lookup micro-benchmark
    t0 = time.perf_counter()
    hits = sum(1 for w in vocab for _ in range(5) if dat.contains(w))
    ms = (time.perf_counter() - t0) * 1000.0
    assert hits == len(vocab) * 5
    print(f"DOUBLE-ARRAY TRIE SELF-TEST PASS: vocab={len(vocab_set)}, fuzz=3000, array_len={len(dat.base)}, density={dat.density():.3f}, lookup_3000_ms={ms:.2f}")


if __name__ == "__main__":
    self_test()
