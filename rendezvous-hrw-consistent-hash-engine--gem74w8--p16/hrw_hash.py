#!/usr/bin/env python3
"""
P16: Rendezvous (HRW) Consistent Hashing Engine
Batch: 20270101-gem-74w8 (gem74w8)
Implements Thaler & Ravishankar (1998) Highest Random Weight (HRW) hashing
with weighted nodes, top-k replica selection, minimal key movement verification,
and performance micro-benchmark.
"""
import argparse
import hashlib
import math
import struct
import sys
import time


def _hash_u64(node: str, key: str) -> int:
    digest = hashlib.blake2b(f"{node}\x00{key}".encode("utf-8"), digest_size=8).digest()
    return struct.unpack(">Q", digest)[0]


def _score(node: str, weight: float, key: str) -> float:
    # Weighted HRW via -weight / ln(u) where u in (0, 1] (equivalent to exponential order stats)
    h = _hash_u64(node, key)
    u = ((h >> 11) + 0.5) / float(1 << 53)
    return -weight / math.log(u)


class RendezvousHash:
    def __init__(self, nodes=None):
        self.nodes = {}
        if nodes:
            if isinstance(nodes, dict):
                for n, w in nodes.items():
                    self.add_node(n, w)
            else:
                for n in nodes:
                    self.add_node(n, 1.0)

    def add_node(self, node: str, weight: float = 1.0):
        if not math.isfinite(weight) or weight <= 0:
            raise ValueError(f"Weight must be finite and positive, got {weight}")
        self.nodes[str(node)] = float(weight)

    def remove_node(self, node: str):
        self.nodes.pop(str(node), None)

    def get_node(self, key: str):
        if not self.nodes:
            return None
        best_node = None
        best_score = -1.0
        for n, w in self.nodes.items():
            sc = _score(n, w, key)
            if sc > best_score or (sc == best_score and (best_node is None or n < best_node)):
                best_score = sc
                best_node = n
        return best_node

    def get_replicas(self, key: str, k: int) -> list:
        if k <= 0 or not self.nodes:
            return []
        ranked = sorted(self.nodes.items(), key=lambda nw: (-_score(nw[0], nw[1], key), nw[0]))
        return [n for n, _ in ranked[:k]]


def self_test() -> int:
    # 1. Uniform distribution across 8 equal nodes (10,000 keys)
    ring = RendezvousHash([f"node-{i}" for i in range(8)])
    keys = [f"key-{i}" for i in range(10000)]
    counts = {}
    before = {}
    for k in keys:
        n = ring.get_node(k)
        counts[n] = counts.get(n, 0) + 1
        before[k] = n
    assert len(counts) == 8
    max_dev = max(abs(c - 1250) / 1250 for c in counts.values())
    assert max_dev < 0.08, f"Imbalanced distribution: max_dev={max_dev:.4f}"

    # 2. Minimal disruption on node removal: only keys on removed node move (~1/8 = 12.5%)
    ring.remove_node("node-3")
    moved = sum(1 for k in keys if ring.get_node(k) != before[k])
    moved_non_removed = sum(1 for k in keys if before[k] != "node-3" and ring.get_node(k) != before[k])
    assert moved_non_removed == 0, f"Unexpected non-removed key movement: {moved_non_removed}"
    move_frac = moved / len(keys)
    assert 0.09 <= move_frac <= 0.16, f"Unexpected move fraction: {move_frac:.4f}"

    # 3. Weighted HRW proportionality (weights 1:2:5 -> expected 12.5%:25%:62.5%)
    wring = RendezvousHash({"small": 1.0, "med": 2.0, "large": 5.0})
    wcounts = {"small": 0, "med": 0, "large": 0}
    for k in keys:
        wcounts[wring.get_node(k)] += 1
    assert abs(wcounts["large"] / len(keys) - 0.625) < 0.025, f"Weighted mismatch: {wcounts}"

    # 4. Top-k replicas uniqueness
    reps = wring.get_replicas("hot-key-42", 2)
    assert len(reps) == 2 and reps[0] == wring.get_node("hot-key-42") and reps[0] != reps[1]

    # 5. Micro-benchmark (2,000 lookups on 16 nodes)
    bench_ring = RendezvousHash([f"shard-{i}" for i in range(16)])
    t0 = time.perf_counter()
    for i in range(2000):
        bench_ring.get_node(f"obj:{i}")
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(f"HRW SELF-TEST PASS: max_dev={max_dev:.4f}, move_frac={move_frac:.4f}, non_removed_moved=0, weighted_large={wcounts['large']/len(keys):.4f}, lookup_2k_16n_ms={dt_ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Rendezvous (HRW) Consistent Hashing Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    ap.print_help()


if __name__ == "__main__":
    main()
