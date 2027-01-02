#!/usr/bin/env python3
"""Heinz-Zobel-Williams (2002) Burst Trie String Dictionary Engine with Differential Fuzz & Benchmark."""
import random, string, time

class Container:
    __slots__ = ("items",)
    def __init__(self):
        self.items = {}  # suffix -> value

class TrieNode:
    __slots__ = ("children", "terminal", "has_terminal")
    def __init__(self):
        self.children = {}  # char -> Container or TrieNode
        self.terminal = None
        self.has_terminal = False

class BurstTrie:
    """Adaptive Burst Trie that bursts flat suffix containers into trie nodes once size > limit."""
    def __init__(self, burst_limit=32):
        if burst_limit < 2:
            raise ValueError("burst_limit must be >= 2")
        self.burst_limit = burst_limit
        self.root = Container()
        self.size = 0
        self.burst_count = 0

    def _burst(self, container):
        node = TrieNode()
        for suffix, val in container.items.items():
            if suffix == "":
                node.has_terminal = True
                node.terminal = val
            else:
                ch, rest = suffix[0], suffix[1:]
                child = node.children.get(ch)
                if child is None:
                    child = Container()
                    node.children[ch] = child
                child.items[rest] = val
        self.burst_count += 1
        return node

    def put(self, key: str, value=True):
        if isinstance(self.root, Container):
            is_new = key not in self.root.items
            self.root.items[key] = value
            if is_new:
                self.size += 1
            if len(self.root.items) > self.burst_limit:
                self.root = self._burst(self.root)
            return

        node = self.root
        idx = 0
        n = len(key)
        while True:
            if idx == n:
                if not node.has_terminal:
                    self.size += 1
                node.has_terminal = True
                node.terminal = value
                return
            ch = key[idx]
            child = node.children.get(ch)
            if child is None:
                c = Container()
                c.items[key[idx+1:]] = value
                node.children[ch] = c
                self.size += 1
                return
            if isinstance(child, Container):
                rest = key[idx+1:]
                if rest not in child.items:
                    self.size += 1
                child.items[rest] = value
                if len(child.items) > self.burst_limit:
                    node.children[ch] = self._burst(child)
                return
            node = child
            idx += 1

    def get(self, key: str, default=None):
        cur = self.root
        idx = 0
        n = len(key)
        while True:
            if isinstance(cur, Container):
                return cur.items.get(key[idx:], default)
            if idx == n:
                return cur.terminal if cur.has_terminal else default
            cur = cur.children.get(key[idx])
            if cur is None:
                return default
            idx += 1

    def delete(self, key: str) -> bool:
        cur = self.root
        idx = 0
        n = len(key)
        while True:
            if isinstance(cur, Container):
                rest = key[idx:]
                if rest in cur.items:
                    del cur.items[rest]
                    self.size -= 1
                    return True
                return False
            if idx == n:
                if cur.has_terminal:
                    cur.has_terminal = False
                    cur.terminal = None
                    self.size -= 1
                    return True
                return False
            cur = cur.children.get(key[idx])
            if cur is None:
                return False
            idx += 1

    def prefix_search(self, prefix: str):
        results = []
        cur = self.root
        idx = 0
        n = len(prefix)
        while idx < n:
            if isinstance(cur, Container):
                rem = prefix[idx:]
                for suf, val in cur.items.items():
                    if suf.startswith(rem):
                        results.append((prefix[:idx] + suf, val))
                return sorted(results)
            cur = cur.children.get(prefix[idx])
            if cur is None:
                return []
            idx += 1

        def dfs(node, acc):
            if isinstance(node, Container):
                for suf, val in node.items.items():
                    results.append((acc + suf, val))
            else:
                if node.has_terminal:
                    results.append((acc, node.terminal))
                for ch in sorted(node.children.keys()):
                    dfs(node.children[ch], acc + ch)

        dfs(cur, prefix)
        return sorted(results)

def run_tests():
    rng = random.Random(11516)
    bt = BurstTrie(burst_limit=16)
    ref = {}
    alphabet = "abcd"
    for step in range(3000):
        k = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 7)))
        op = rng.random()
        if op < 0.55:
            val = step
            bt.put(k, val)
            ref[k] = val
        elif op < 0.80:
            assert bt.get(k) == ref.get(k), f"Mismatch on get({k!r})"
        elif op < 0.92:
            d1 = bt.delete(k)
            d2 = k in ref
            if d2: del ref[k]
            assert d1 == d2, f"Mismatch on delete({k!r})"
        else:
            p = k[:rng.randint(0, min(3, len(k)))]
            got = bt.prefix_search(p)
            exp = sorted((kk, vv) for kk, vv in ref.items() if kk.startswith(p))
            assert got == exp, f"Mismatch on prefix_search({p!r})"
        assert bt.size == len(ref)

    # Microbenchmark: 20k inserts + 20k lookups
    keys = [f"prod_{i % 200:03d}_{i:05d}" for i in range(20000)]
    t0 = time.perf_counter()
    bt2 = BurstTrie(burst_limit=32)
    for i, k in enumerate(keys):
        bt2.put(k, i)
    t1 = time.perf_counter()
    hits = sum(1 for k in keys if bt2.get(k) is not None)
    t2 = time.perf_counter()
    assert hits == 20000 and bt2.burst_count > 10
    print(f"P16 BURST TRIE PASS: 3000-step fuzz=OK (bursts={bt.burst_count}), 20k insert={(t1-t0)*1000:.1f}ms, 20k lookup={(t2-t1)*1000:.1f}ms (bursts={bt2.burst_count})")

if __name__ == "__main__":
    run_tests()
