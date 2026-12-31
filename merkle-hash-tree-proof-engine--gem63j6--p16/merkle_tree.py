#!/usr/bin/env python3
"""
P16: RFC 6962 Domain-Separated Merkle Hash Tree & O(log N) Inclusion Proof Engine
Batch: 20261231-gem-63j6 (gem63j6)
"""
import argparse
import hashlib
import random
import sys
import time
from typing import List, Tuple

LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"


def hash_leaf(data: bytes) -> bytes:
    return hashlib.sha256(LEAF_PREFIX + data).digest()


def hash_node(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(NODE_PREFIX + left + right).digest()


class MerkleTree:
    """Binary Merkle Hash Tree using RFC 6962 0x00/0x01 domain separation and odd-node promotion."""

    def __init__(self, leaves: List[bytes]):
        self._raw_count = len(leaves)
        self._levels: List[List[bytes]] = []
        if not leaves:
            self._root = hashlib.sha256(b"").digest()
            return
        cur = [hash_leaf(x) for x in leaves]
        self._levels.append(cur)
        while len(cur) > 1:
            nxt = []
            for i in range(0, len(cur), 2):
                if i + 1 < len(cur):
                    nxt.append(hash_node(cur[i], cur[i + 1]))
                else:
                    nxt.append(cur[i])  # odd node promoted cleanly without duplication forgery
            self._levels.append(nxt)
            cur = nxt
        self._root = cur[0]

    @property
    def root(self) -> bytes:
        return self._root

    def proof(self, index: int) -> List[Tuple[str, bytes]]:
        if index < 0 or index >= self._raw_count:
            raise IndexError(f"Leaf index {index} out of range [0, {self._raw_count})")
        path: List[Tuple[str, bytes]] = []
        idx = index
        for level in self._levels[:-1]:
            if idx % 2 == 0:
                if idx + 1 < len(level):
                    path.append(("R", level[idx + 1]))
            else:
                path.append(("L", level[idx - 1]))
            idx //= 2
        return path

    @staticmethod
    def verify_proof(leaf_data: bytes, proof: List[Tuple[str, bytes]], expected_root: bytes) -> bool:
        h = hash_leaf(leaf_data)
        for side, sib in proof:
            if side == "L":
                h = hash_node(sib, h)
            elif side == "R":
                h = hash_node(h, sib)
            else:
                return False
        return h == expected_root


def self_test() -> int:
    # 1. Exhaustive inclusion proof check for sizes 1..33 (odd, even, power-of-2)
    for n in range(1, 34):
        leaves = [f"tx-{n}-{i}".encode() for i in range(n)]
        mt = MerkleTree(leaves)
        for i, leaf in enumerate(leaves):
            pf = mt.proof(i)
            assert MerkleTree.verify_proof(leaf, pf, mt.root), f"Proof failed n={n} i={i}"
            assert not MerkleTree.verify_proof(leaf + b"x", pf, mt.root), "Tampered leaf accepted!"
            if pf:
                bad_pf = [(("L" if pf[0][0] == "R" else "R"), pf[0][1])] + pf[1:]
                assert not MerkleTree.verify_proof(leaf, bad_pf, mt.root), "Swapped side accepted!"

    # 2. Second-preimage resistance check (internal node concat as leaf must not match root)
    l2 = [b"alpha", b"beta"]
    mt2 = MerkleTree(l2)
    forged_leaf = hash_leaf(b"alpha") + hash_leaf(b"beta")
    mt_forged = MerkleTree([forged_leaf])
    assert mt_forged.root != mt2.root, "Domain separation failed second-preimage check!"

    # 3. 2,000-leaf build & random proof benchmark
    rng = random.Random(63)
    big = [f"record-{i}-{rng.randrange(10**9)}".encode() for i in range(2000)]
    t0 = time.perf_counter()
    mt_big = MerkleTree(big)
    t_build = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    for idx in rng.sample(range(2000), 200):
        pf = mt_big.proof(idx)
        assert MerkleTree.verify_proof(big[idx], pf, mt_big.root)
    t_verify = (time.perf_counter() - t1) * 1000.0
    print(f"MERKLE SELF-TEST PASS: sizes=1..33, second_preimage=SAFE, build_2000_ms={t_build:.2f}, verify_200_ms={t_verify:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="RFC 6962 Merkle Hash Tree Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    print("Run with --self-test to execute exhaustive verification and benchmark.")


if __name__ == "__main__":
    main()
