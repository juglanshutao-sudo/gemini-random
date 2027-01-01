#!/usr/bin/env python3
"""Hex-Nibble Merkle Patricia Trie & Cryptographic Proof Engine (P16 / gem93q8).

Implements an Ethereum-inspired Hex-Nibble Merkle Patricia Trie (MPT) with:
- Compact Hex-Prefix (HP) encoding for Leaf and Extension paths
- 4 node types: Empty, Leaf, Extension, 16-way Branch (+ value slot)
- Canonical deterministic serialization + SHA-256 node hashing
- Stateless inclusion & exclusion Merkle proof generation and verification
- Full delete with structural branch collapse (order-independent root hash)
- Built-in 2,000-step differential fuzz test against Python dict
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import struct
import sys
from dataclasses import dataclass
from typing import Any

EMPTY_HASH = hashlib.sha256(b"\x00").digest()


def bytes_to_nibbles(data: bytes) -> tuple[int, ...]:
    out: list[int] = []
    for b in data:
        out.append(b >> 4)
        out.append(b & 0x0F)
    return tuple(out)


def hp_encode(nibbles: tuple[int, ...], is_leaf: bool) -> bytes:
    """Ethereum Yellow Paper Appendix C Hex-Prefix (HP) encoding."""
    flag = 2 if is_leaf else 0
    if len(nibbles) % 2 == 1:
        flag += 1
        first = (flag << 4) | nibbles[0]
        rest = nibbles[1:]
    else:
        first = flag << 4
        rest = nibbles
    out = bytearray([first])
    for i in range(0, len(rest), 2):
        out.append((rest[i] << 4) | rest[i + 1])
    return bytes(out)


def hp_decode(encoded: bytes) -> tuple[tuple[int, ...], bool]:
    if not encoded:
        raise ValueError("Empty HP-encoded bytes")
    first = encoded[0]
    flag = first >> 4
    if flag not in (0, 1, 2, 3):
        raise ValueError(f"Non-canonical HP flag nibble: {flag}")
    is_leaf = flag >= 2
    is_odd = (flag % 2) == 1
    if not is_odd and (first & 0x0F) != 0:
        raise ValueError(f"Non-zero padding nibble in even-length HP prefix: 0x{first:02x}")
    nibbles: list[int] = []
    if is_odd:
        nibbles.append(first & 0x0F)
    for b in encoded[1:]:
        nibbles.append(b >> 4)
        nibbles.append(b & 0x0F)
    return tuple(nibbles), is_leaf


def _common_prefix_len(a: tuple[int, ...], b: tuple[int, ...]) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


@dataclass(frozen=True)
class LeafNode:
    path: tuple[int, ...]
    value: bytes


@dataclass(frozen=True)
class ExtensionNode:
    path: tuple[int, ...]
    child_hash: bytes


@dataclass(frozen=True)
class BranchNode:
    children: tuple[bytes | None, ...]  # length 16
    value: bytes | None = None


Node = LeafNode | ExtensionNode | BranchNode


def _pack_bytes(b: bytes) -> bytes:
    return struct.pack(">I", len(b)) + b


def _unpack_bytes(buf: bytes, offset: int) -> tuple[bytes, int]:
    if offset + 4 > len(buf):
        raise ValueError("Truncated length prefix")
    (length,) = struct.unpack_from(">I", buf, offset)
    offset += 4
    if offset + length > len(buf):
        raise ValueError("Truncated byte payload")
    return buf[offset:offset + length], offset + length


def serialize_node(node: Node) -> bytes:
    if isinstance(node, LeafNode):
        return b"\x01" + _pack_bytes(hp_encode(node.path, True)) + _pack_bytes(node.value)
    if isinstance(node, ExtensionNode):
        return b"\x02" + _pack_bytes(hp_encode(node.path, False)) + _pack_bytes(node.child_hash)
    if isinstance(node, BranchNode):
        parts = [b"\x03"]
        for c in node.children:
            parts.append(b"\x01" + c if c is not None else b"\x00")
        if node.value is not None:
            parts.append(b"\x01" + _pack_bytes(node.value))
        else:
            parts.append(b"\x00")
        return b"".join(parts)
    raise TypeError(f"Unknown node type: {type(node)}")


def deserialize_node(raw: bytes) -> Node:
    if not raw:
        raise ValueError("Empty node bytes")
    tag = raw[0]
    off = 1
    if tag == 1:
        hp, off = _unpack_bytes(raw, off)
        val, off = _unpack_bytes(raw, off)
        if off != len(raw):
            raise ValueError("Trailing bytes in LeafNode")
        path, is_leaf = hp_decode(hp)
        if not is_leaf:
            raise ValueError("LeafNode tag mismatch with HP flag")
        return LeafNode(path=path, value=val)
    if tag == 2:
        hp, off = _unpack_bytes(raw, off)
        ch, off = _unpack_bytes(raw, off)
        if off != len(raw) or len(ch) != 32:
            raise ValueError("Invalid ExtensionNode encoding")
        path, is_leaf = hp_decode(hp)
        if is_leaf:
            raise ValueError("ExtensionNode tag mismatch with HP flag")
        return ExtensionNode(path=path, child_hash=ch)
    if tag == 3:
        children: list[bytes | None] = []
        for _ in range(16):
            if off >= len(raw):
                raise ValueError("Truncated BranchNode children")
            present = raw[off]
            off += 1
            if present == 1:
                if off + 32 > len(raw):
                    raise ValueError("Truncated BranchNode child hash")
                children.append(raw[off:off + 32])
                off += 32
            elif present == 0:
                children.append(None)
            else:
                raise ValueError("Invalid BranchNode presence flag")
        if off >= len(raw):
            raise ValueError("Truncated BranchNode value flag")
        has_val = raw[off]
        off += 1
        if has_val == 1:
            val, off = _unpack_bytes(raw, off)
        elif has_val == 0:
            val = None
        else:
            raise ValueError("Invalid BranchNode value flag")
        if off != len(raw):
            raise ValueError("Trailing bytes in BranchNode")
        return BranchNode(children=tuple(children), value=val)
    raise ValueError(f"Unknown node tag: {tag}")


def hash_node(raw: bytes) -> bytes:
    return hashlib.sha256(raw).digest()


class MerklePatriciaTrie:
    """In-memory Hex-Nibble Merkle Patricia Trie backed by a content-addressed store."""

    def __init__(self) -> None:
        self._db: dict[bytes, bytes] = {}
        self._root: bytes | None = None

    def root_hash(self) -> bytes:
        return self._root if self._root is not None else EMPTY_HASH

    def root_hex(self) -> str:
        return self.root_hash().hex()

    def _store(self, node: Node) -> bytes:
        raw = serialize_node(node)
        h = hash_node(raw)
        self._db[h] = raw
        return h

    def _load(self, node_hash: bytes) -> Node:
        return deserialize_node(self._db[node_hash])

    def get(self, key: bytes) -> bytes | None:
        if self._root is None:
            return None
        return self._get(self._root, bytes_to_nibbles(key))

    def _get(self, node_hash: bytes, path: tuple[int, ...]) -> bytes | None:
        node = self._load(node_hash)
        if isinstance(node, LeafNode):
            return node.value if node.path == path else None
        if isinstance(node, ExtensionNode):
            if len(path) >= len(node.path) and path[:len(node.path)] == node.path:
                return self._get(node.child_hash, path[len(node.path):])
            return None
        if isinstance(node, BranchNode):
            if not path:
                return node.value
            ch = node.children[path[0]]
            return self._get(ch, path[1:]) if ch is not None else None
        return None

    def put(self, key: bytes, value: bytes) -> None:
        self._root = self._put(self._root, bytes_to_nibbles(key), value)

    def _put(self, node_hash: bytes | None, path: tuple[int, ...], value: bytes) -> bytes:
        if node_hash is None:
            return self._store(LeafNode(path=path, value=value))

        node = self._load(node_hash)

        if isinstance(node, LeafNode):
            if node.path == path:
                return self._store(LeafNode(path=path, value=value))
            cpl = _common_prefix_len(node.path, path)
            children: list[bytes | None] = [None] * 16
            b_val: bytes | None = None
            if cpl == len(node.path):
                b_val = node.value
            else:
                children[node.path[cpl]] = self._store(LeafNode(path=node.path[cpl + 1:], value=node.value))
            if cpl == len(path):
                b_val = value
            else:
                children[path[cpl]] = self._store(LeafNode(path=path[cpl + 1:], value=value))
            branch_h = self._store(BranchNode(children=tuple(children), value=b_val))
            if cpl > 0:
                return self._store(ExtensionNode(path=path[:cpl], child_hash=branch_h))
            return branch_h

        if isinstance(node, ExtensionNode):
            cpl = _common_prefix_len(node.path, path)
            if cpl == len(node.path):
                new_child = self._put(node.child_hash, path[cpl:], value)
                return self._store(ExtensionNode(path=node.path, child_hash=new_child))
            children = [None] * 16
            b_val = None
            # Remaining part of existing extension
            rem_ext = node.path[cpl + 1:]
            if rem_ext:
                children[node.path[cpl]] = self._store(ExtensionNode(path=rem_ext, child_hash=node.child_hash))
            else:
                children[node.path[cpl]] = node.child_hash
            # New key path
            if cpl == len(path):
                b_val = value
            else:
                children[path[cpl]] = self._store(LeafNode(path=path[cpl + 1:], value=value))
            branch_h = self._store(BranchNode(children=tuple(children), value=b_val))
            if cpl > 0:
                return self._store(ExtensionNode(path=path[:cpl], child_hash=branch_h))
            return branch_h

        if isinstance(node, BranchNode):
            children = list(node.children)
            if not path:
                return self._store(BranchNode(children=tuple(children), value=value))
            idx = path[0]
            children[idx] = self._put(children[idx], path[1:], value)
            return self._store(BranchNode(children=tuple(children), value=node.value))

        raise TypeError("Unexpected node")

    def delete(self, key: bytes) -> bool:
        if self._root is None:
            return False
        new_root, deleted = self._delete(self._root, bytes_to_nibbles(key))
        self._root = new_root
        return deleted

    def _delete(self, node_hash: bytes, path: tuple[int, ...]) -> tuple[bytes | None, bool]:
        node = self._load(node_hash)

        if isinstance(node, LeafNode):
            if node.path == path:
                return None, True
            return node_hash, False

        if isinstance(node, ExtensionNode):
            if len(path) < len(node.path) or path[:len(node.path)] != node.path:
                return node_hash, False
            new_child, deleted = self._delete(node.child_hash, path[len(node.path):])
            if not deleted:
                return node_hash, False
            if new_child is None:
                return None, True
            child_node = self._load(new_child)
            if isinstance(child_node, LeafNode):
                return self._store(LeafNode(path=node.path + child_node.path, value=child_node.value)), True
            if isinstance(child_node, ExtensionNode):
                return self._store(ExtensionNode(path=node.path + child_node.path, child_hash=child_node.child_hash)), True
            return self._store(ExtensionNode(path=node.path, child_hash=new_child)), True

        if isinstance(node, BranchNode):
            children = list(node.children)
            val = node.value
            if not path:
                if val is None:
                    return node_hash, False
                val = None
            else:
                idx = path[0]
                ch = children[idx]
                if ch is None:
                    return node_hash, False
                new_ch, deleted = self._delete(ch, path[1:])
                if not deleted:
                    return node_hash, False
                children[idx] = new_ch
            return self._normalize_branch(children, val), True

        raise TypeError("Unexpected node")

    def _normalize_branch(self, children: list[bytes | None], val: bytes | None) -> bytes | None:
        non_empty = [(i, c) for i, c in enumerate(children) if c is not None]
        if not non_empty and val is None:
            return None
        if not non_empty and val is not None:
            return self._store(LeafNode(path=(), value=val))
        if len(non_empty) == 1 and val is None:
            idx, ch_hash = non_empty[0]
            child = self._load(ch_hash)
            if isinstance(child, LeafNode):
                return self._store(LeafNode(path=(idx,) + child.path, value=child.value))
            if isinstance(child, ExtensionNode):
                return self._store(ExtensionNode(path=(idx,) + child.path, child_hash=child.child_hash))
            return self._store(ExtensionNode(path=(idx,), child_hash=ch_hash))
        return self._store(BranchNode(children=tuple(children), value=val))

    def prove(self, key: bytes) -> list[bytes]:
        """Generate a cryptographic inclusion or exclusion Merkle proof."""
        if self._root is None:
            return []
        proof: list[bytes] = []
        path = bytes_to_nibbles(key)
        curr: bytes | None = self._root
        while curr is not None:
            raw = self._db[curr]
            proof.append(raw)
            node = deserialize_node(raw)
            if isinstance(node, LeafNode):
                break
            elif isinstance(node, ExtensionNode):
                if len(path) >= len(node.path) and path[:len(node.path)] == node.path:
                    path = path[len(node.path):]
                    curr = node.child_hash
                else:
                    break
            elif isinstance(node, BranchNode):
                if not path:
                    break
                ch = node.children[path[0]]
                if ch is None:
                    break
                path = path[1:]
                curr = ch
        return proof


def verify_proof(root_hash: bytes, key: bytes, proof: list[bytes]) -> tuple[bool, bytes | None]:
    """Stateless verifier for both inclusion (returns True, value) and exclusion (returns True, None).

    Returns (False, None) if the proof is malformed, tampered, or inconsistent with root_hash.
    """
    if root_hash == EMPTY_HASH:
        return (len(proof) == 0, None)
    if not proof:
        return (False, None)

    path = bytes_to_nibbles(key)
    expected_hash = root_hash

    for idx, raw in enumerate(proof):
        if hash_node(raw) != expected_hash:
            return (False, None)
        try:
            node = deserialize_node(raw)
        except ValueError:
            return (False, None)

        is_last = (idx == len(proof) - 1)

        if isinstance(node, LeafNode):
            if not is_last:
                return (False, None)
            if node.path == path:
                return (True, node.value)  # Verified inclusion
            return (True, None)  # Verified exclusion (divergent leaf)

        if isinstance(node, ExtensionNode):
            if len(path) >= len(node.path) and path[:len(node.path)] == node.path:
                if is_last:
                    return (False, None)  # Incomplete proof
                path = path[len(node.path):]
                expected_hash = node.child_hash
            else:
                if not is_last:
                    return (False, None)
                return (True, None)  # Verified exclusion (divergent extension)

        elif isinstance(node, BranchNode):
            if not path:
                if not is_last:
                    return (False, None)
                return (True, node.value)  # Inclusion if value != None, else exclusion
            ch = node.children[path[0]]
            if ch is None:
                if not is_last:
                    return (False, None)
                return (True, None)  # Verified exclusion (empty branch slot)
            if is_last:
                return (False, None)  # Incomplete proof
            path = path[1:]
            expected_hash = ch

    return (False, None)


def run_self_test() -> int:
    # 1. HP encoding roundtrip
    for nibs in [(), (1,), (1, 2), (0, 15, 7), (10, 11, 12, 13)]:
        for is_leaf in (False, True):
            enc = hp_encode(nibs, is_leaf)
            dec_nibs, dec_leaf = hp_decode(enc)
            assert dec_nibs == nibs and dec_leaf == is_leaf

    # 2. Order-independence test across 5 permutations
    items = [
        (b"do", b"verb"), (b"dog", b"puppy"), (b"doge", b"coin"),
        (b"horse", b"stallion"), (b"house", b"building"), (b"a", b"1"),
    ]
    rng = random.Random(93016)
    roots = set()
    for _ in range(5):
        perm = items[:]
        rng.shuffle(perm)
        t = MerklePatriciaTrie()
        for k, v in perm:
            t.put(k, v)
        roots.add(t.root_hash())
    assert len(roots) == 1, "Root hash must be order-independent!"

    # 3. Inclusion, exclusion, and tamper rejection
    t = MerklePatriciaTrie()
    for k, v in items:
        t.put(k, v)
    root = t.root_hash()
    for k, v in items:
        pr = t.prove(k)
        ok, got = verify_proof(root, k, pr)
        assert ok and got == v
    for missing in [b"d", b"doggy", b"zebra", b"hor", b""]:
        pr = t.prove(missing)
        ok, got = verify_proof(root, missing, pr)
        assert ok and got is None

    # Tamper tests
    good_pr = t.prove(b"dog")
    bad_root = bytes([root[0] ^ 0xFF]) + root[1:]
    assert verify_proof(bad_root, b"dog", good_pr) == (False, None)
    tampered_node = bytearray(good_pr[-1])
    tampered_node[-1] ^= 0x01
    assert verify_proof(root, b"dog", good_pr[:-1] + [bytes(tampered_node)]) == (False, None)
    assert verify_proof(root, b"dog", good_pr[:-1]) == (False, None)  # Truncated proof

    # 4. 2,000-step differential fuzz test against Python dict
    fuzz_trie = MerklePatriciaTrie()
    ref: dict[bytes, bytes] = {}
    key_pool = [f"k{i:03d}".encode() for i in range(60)] + [b"a", b"ab", b"abc", b"abd", b"ac"]
    for step in range(2000):
        op = rng.random()
        k = rng.choice(key_pool)
        if op < 0.55:
            val = f"v{step}_{rng.randint(0, 9999)}".encode()
            fuzz_trie.put(k, val)
            ref[k] = val
        elif op < 0.80:
            got_del = fuzz_trie.delete(k)
            exp_del = k in ref
            assert got_del == exp_del
            ref.pop(k, None)
        else:
            assert fuzz_trie.get(k) == ref.get(k)
        if step % 50 == 0:
            r_h = fuzz_trie.root_hash()
            for sample_k in rng.sample(key_pool, 6):
                pr = fuzz_trie.prove(sample_k)
                ok, pv = verify_proof(r_h, sample_k, pr)
                assert ok and pv == ref.get(sample_k)

    # Verify fresh rebuild matches incremental root hash after 2,000 puts/deletes!
    rebuilt = MerklePatriciaTrie()
    for k, v in ref.items():
        rebuilt.put(k, v)
    assert fuzz_trie.root_hash() == rebuilt.root_hash(), "Incremental delete/put root diverged from canonical rebuild!"

    # Delete all remaining keys -> must return to EMPTY_HASH
    for k in list(ref.keys()):
        assert fuzz_trie.delete(k) is True
    assert fuzz_trie.root_hash() == EMPTY_HASH
    assert verify_proof(EMPTY_HASH, b"any", []) == (True, None)

    for bad_hp in (b"\x40", b"\x05\x12", b"\x2f\xab"):
        try:
            hp_decode(bad_hp)
            raise AssertionError(f"hp_decode accepted non-canonical {bad_hp.hex()}")
        except ValueError:
            pass
        print(f"SELF-TEST PASS: order_independent=True, tamper_rejected=True, fuzz_2000_steps=PASS, final_keys={len(ref)}, empty_root_restored=True")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Hex-Nibble Merkle Patricia Trie & Proof Engine")
    ap.add_argument("--self-test", action="store_true", help="Run unit & 2,000-step differential fuzz suite")
    ap.add_argument("--demo", action="store_true", help="Print JSON demo of root hash and inclusion/exclusion proofs")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if args.demo:
        t = MerklePatriciaTrie()
        for k, v in [(b"acct:alice", b"100"), (b"acct:bob", b"250"), (b"acct:carol", b"75")]:
            t.put(k, v)
        inc_p = t.prove(b"acct:bob")
        exc_p = t.prove(b"acct:dave")
        print(json.dumps({
            "root_hash": t.root_hex(),
            "inclusion_bob": {"nodes": len(inc_p), "verified": verify_proof(t.root_hash(), b"acct:bob", inc_p)[0]},
            "exclusion_dave": {"nodes": len(exc_p), "verified": verify_proof(t.root_hash(), b"acct:dave", exc_p)[0]},
        }, indent=2))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
