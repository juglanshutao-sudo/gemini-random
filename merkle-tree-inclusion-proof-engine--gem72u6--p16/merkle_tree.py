#!/usr/bin/env python3
"""
P16: Domain-Separated SHA-256 Merkle Tree & O(log n) Inclusion Proof Engine
Batch: 20261231-gem-72u6 (gem72u6)

Design note:
- Uses RFC 6962-style domain separation (0x00 leaf prefix, 0x01 internal node prefix)
  to prevent second-preimage attacks where internal nodes masquerade as leaves.
- Uses Bitcoin-style balanced-level odd-node duplication (duplicating the last node on
  an odd level) rather than RFC 6962 Section 2.1 largest-power-of-two subtree splitting.
"""
import hashlib
import random
import time
from typing import List, Tuple

LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"


def hash_leaf(data: bytes) -> bytes:
    return hashlib.sha256(LEAF_PREFIX + data).digest()


def hash_node(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(NODE_PREFIX + left + right).digest()


class MerkleTree:
    """Domain-separated SHA-256 Merkle tree (0x00/0x01 prefixes, Bitcoin-style odd-node duplication)."""

    def __init__(self, leaves: List[bytes]):
        if not leaves:
            raise ValueError("MerkleTree requires at least one leaf")
        self._leaves = list(leaves)
        self._levels: List[List[bytes]] = [[hash_leaf(x) for x in self._leaves]]
        while len(self._levels[-1]) > 1:
            cur = self._levels[-1]
            nxt = []
            for i in range(0, len(cur), 2):
                left = cur[i]
                right = cur[i + 1] if i + 1 < len(cur) else cur[i]
                nxt.append(hash_node(left, right))
            self._levels.append(nxt)

    @property
    def root(self) -> bytes:
        return self._levels[-1][0]

    def __len__(self) -> int:
        return len(self._leaves)

    def inclusion_proof(self, index: int) -> List[Tuple[str, bytes]]:
        if index < 0 or index >= len(self._leaves):
            raise IndexError(f"Leaf index {index} out of range [0, {len(self._leaves)})")
        proof: List[Tuple[str, bytes]] = []
        idx = index
        for level in self._levels[:-1]:
            if idx % 2 == 0:
                sib = level[idx + 1] if idx + 1 < len(level) else level[idx]
                proof.append(("R", sib))
            else:
                proof.append(("L", level[idx - 1]))
            idx //= 2
        return proof

    @staticmethod
    def verify_proof(leaf_data: bytes, proof: List[Tuple[str, bytes]], expected_root: bytes) -> bool:
        h = hash_leaf(leaf_data)
        for side, sib in proof:
            if side == "R":
                h = hash_node(h, sib)
            elif side == "L":
                h = hash_node(sib, h)
            else:
                return False
        return h == expected_root


def self_test() -> int:
    # 1. Domain separation check (internal node cannot masquerade as leaf)
    a, b = b"alpha", b"beta"
    t2 = MerkleTree([a, b])
    forged_leaf = hash_leaf(a) + hash_leaf(b)
    assert hash_leaf(forged_leaf) != t2.root, "Domain separation failed!"

    # 2. Exhaustive proof & tamper test across odd/even/power-of-two sizes
    rng = random.Random(7201)
    for n in (1, 2, 3, 5, 8, 13, 31, 64):
        items = [f"rec-{n}-{i}-{rng.randrange(10**6)}".encode() for i in range(n)]
        mt = MerkleTree(items)
        for idx in range(n):
            pf = mt.inclusion_proof(idx)
            assert MerkleTree.verify_proof(items[idx], pf, mt.root)
            # Single-bit tamper must fail
            tampered = bytearray(items[idx])
            tampered[0] ^= 0x01
            assert not MerkleTree.verify_proof(bytes(tampered), pf, mt.root)
            # Proof sibling tamper must fail
            if pf:
                bad_pf = list(pf)
                side, sib = bad_pf[0]
                bad_sib = bytearray(sib)
                bad_sib[0] ^= 0x80
                bad_pf[0] = (side, bytes(bad_sib))
                assert not MerkleTree.verify_proof(items[idx], bad_pf, mt.root)

    # 3. 2,000-leaf benchmark
    big = [f"tx-{i}".encode() for i in range(2000)]
    t0 = time.perf_counter()
    mt_big = MerkleTree(big)
    t_build = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    for i in range(0, 2000, 10):
        pf = mt_big.inclusion_proof(i)
        assert MerkleTree.verify_proof(big[i], pf, mt_big.root)
    t_verify = (time.perf_counter() - t1) * 1000.0
    print(f"MERKLE SELF-TEST PASS: sizes=8, domain_sep=OK, build_2000_ms={t_build:.2f}, verify_200_ms={t_verify:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
