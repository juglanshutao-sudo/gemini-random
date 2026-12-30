#!/usr/bin/env python3
"""BK-Tree (Burkhard-Keller Tree) Metric-Space Fuzzy Edit-Distance Search Engine.

Implements exact Levenshtein distance (a true metric satisfying triangle inequality),
BK-Tree indexing with triangle-inequality pruning [d - k, d + k], exactness verification
against linear brute-force scan, and pruning speedup benchmarking.
"""
import argparse
import json
import random
import string
import sys
import time


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


class BKNode:
    __slots__ = ("word", "children")

    def __init__(self, word: str):
        self.word = word
        self.children = {}


class BKTree:
    def __init__(self, dist_fn=levenshtein):
        self.dist_fn = dist_fn
        self.root = None
        self.size = 0

    def insert(self, word: str) -> bool:
        if self.root is None:
            self.root = BKNode(word)
            self.size = 1
            return True
        node = self.root
        while True:
            d = self.dist_fn(word, node.word)
            if d == 0:
                return False
            nxt = node.children.get(d)
            if nxt is None:
                node.children[d] = BKNode(word)
                self.size += 1
                return True
            node = nxt

    def search(self, query: str, max_dist: int):
        if self.root is None or max_dist < 0:
            return [], 0
        matches = []
        visited = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            visited += 1
            d = self.dist_fn(query, node.word)
            if d <= max_dist:
                matches.append((d, node.word))
            lo, hi = d - max_dist, d + max_dist
            for edge_d, child in node.children.items():
                if lo <= edge_d <= hi:
                    stack.append(child)
        matches.sort(key=lambda x: (x[0], x[1]))
        return matches, visited


def brute_force_search(words, query: str, max_dist: int):
    matches = []
    for w in words:
        d = levenshtein(query, w)
        if d <= max_dist:
            matches.append((d, w))
    matches.sort(key=lambda x: (x[0], x[1]))
    return matches, len(words)


def run_benchmark(n_words: int = 2000, n_queries: int = 40, seed: int = 4716):
    rng = random.Random(seed)
    alphabet = string.ascii_lowercase[:12]
    vocab = set()
    while len(vocab) < n_words:
        length = rng.randint(6, 11)
        vocab.add("".join(rng.choice(alphabet) for _ in range(length)))
    words = sorted(vocab)

    tree = BKTree()
    t0 = time.perf_counter()
    for w in words:
        tree.insert(w)
    build_ms = (time.perf_counter() - t0) * 1000.0

    # Generate realistic typo queries (1-2 edits from sampled words)
    queries = []
    for _ in range(n_queries):
        base = rng.choice(words)
        pos = rng.randrange(len(base))
        q = base[:pos] + rng.choice(alphabet) + base[pos + 1:]
        queries.append(q)

    summary = {"n_words": n_words, "n_queries": n_queries, "build_ms": round(build_ms, 2), "radii": {}}
    for k in (1, 2):
        bk_visited = 0
        bf_visited = 0
        t_bk = time.perf_counter()
        bk_outs = []
        for q in queries:
            m, v = tree.search(q, k)
            bk_visited += v
            bk_outs.append(m)
        bk_ms = (time.perf_counter() - t_bk) * 1000.0

        t_bf = time.perf_counter()
        bf_outs = []
        for q in queries:
            m, v = brute_force_search(words, q, k)
            bf_visited += v
            bf_outs.append(m)
        bf_ms = (time.perf_counter() - t_bf) * 1000.0

        assert bk_outs == bf_outs, f"Exactness mismatch at k={k}!"
        prune_ratio = 1.0 - (bk_visited / bf_visited)
        summary["radii"][str(k)] = {
            "exact_match": True,
            "bk_avg_visited": round(bk_visited / n_queries, 1),
            "bf_avg_visited": round(bf_visited / n_queries, 1),
            "pruned_fraction": round(prune_ratio, 4),
            "bk_ms": round(bk_ms, 2),
            "bf_ms": round(bf_ms, 2),
            "speedup": round(bf_ms / max(bk_ms, 1e-6), 2),
        }
    return summary


def run_self_test():
    # Metric axioms check
    triples = [("kitten", "sitting", "sitten"), ("book", "back", "bake"), ("", "abc", "ab")]
    for x, y, z in triples:
        assert levenshtein(x, x) == 0
        assert levenshtein(x, y) == levenshtein(y, x)
        assert levenshtein(x, z) <= levenshtein(x, y) + levenshtein(y, z)

    res = run_benchmark(n_words=1500, n_queries=30, seed=4716)
    assert res["radii"]["1"]["exact_match"] and res["radii"]["2"]["exact_match"]
    assert res["radii"]["1"]["pruned_fraction"] > 0.50, f"Expected >50% pruning at k=1, got {res['radii']['1']}"
    print("PASS: BK-Tree exactness & pruning benchmark verified:", json.dumps(res, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="BK-Tree Metric-Space Fuzzy Search Engine")
    parser.add_argument("--self-test", action="store_true", help="Run exactness and pruning self-test")
    parser.add_argument("--benchmark", action="store_true", help="Run benchmark and print JSON")
    parser.add_argument("--words", type=int, default=2000, help="Dictionary size for benchmark")
    parser.add_argument("--queries", type=int, default=40, help="Number of queries for benchmark")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if args.benchmark:
        print(json.dumps(run_benchmark(args.words, args.queries), ensure_ascii=False, indent=2))
        return 0
    run_self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
