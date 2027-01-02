"""Binary Merkle Tree (RFC 6962 odd-node promotion), Sparse Merkle Tree (collision-safe), & Hexary MPT with Inclusion/Non-Inclusion Proofs."""
from __future__ import annotations

import hashlib


def _h(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _lp(b: bytes) -> bytes:
    return len(b).to_bytes(4, "big") + b


class BinaryMerkleTree:
    """Binary Merkle tree promoting odd nodes without duplicating leaves (prevents second-preimage/odd-leaf collision)."""

    def __init__(self, leaves: list[bytes]):
        if not leaves:
            raise ValueError("leaves must be non-empty")
        self.leaf_count = len(leaves)
        self.levels: list[list[bytes]] = [[_h(b"\x00" + x) for x in leaves]]
        cur = self.levels[0]
        while len(cur) > 1:
            nxt = []
            for i in range(0, len(cur), 2):
                if i + 1 < len(cur):
                    nxt.append(_h(b"\x01" + cur[i] + cur[i + 1]))
                else:
                    nxt.append(cur[i])  # Promote odd node without duplication
            self.levels.append(nxt)
            cur = nxt

    @property
    def root(self) -> bytes:
        return _h(b"\x02" + self.leaf_count.to_bytes(8, "big") + self.levels[-1][0])

    def prove(self, index: int) -> list[tuple[str, bytes]]:
        if not (0 <= index < self.leaf_count):
            raise IndexError("leaf index out of range")
        proof: list[tuple[str, bytes]] = []
        idx = index
        for lvl in self.levels[:-1]:
            if idx % 2 == 0:
                if idx + 1 < len(lvl):
                    proof.append(("R", lvl[idx + 1]))
            else:
                proof.append(("L", lvl[idx - 1]))
            idx //= 2
        return proof

    @staticmethod
    def verify(leaf: bytes, proof: list[tuple[str, bytes]], root: bytes, leaf_count: int) -> bool:
        h = _h(b"\x00" + leaf)
        for side, sib in proof:
            h = _h(b"\x01" + h + sib) if side == "R" else _h(b"\x01" + sib + h)
        return _h(b"\x02" + leaf_count.to_bytes(8, "big") + h) == root


class SparseMerkleTree:
    """Collision-safe Sparse Merkle Tree storing (full_key_hash, value) in leaves with cached nodes."""

    def __init__(self, depth: int = 16):
        if not (1 <= depth <= 64):
            raise ValueError("depth must be in [1, 64]")
        self.depth = depth
        self.defaults = [_h(b"SMT_EMPTY")]
        for _ in range(depth):
            self.defaults.append(_h(b"\x01" + self.defaults[-1] + self.defaults[-1]))
        self.store: dict[int, tuple[bytes, bytes]] = {}
        self._cache: dict[tuple[int, int], bytes] = {}

    def _slot(self, key: bytes) -> tuple[bytes, int]:
        kh = _h(key)
        slot = int.from_bytes(kh[:8], "big") & ((1 << self.depth) - 1)
        return kh, slot

    def update(self, key: bytes, val: bytes) -> None:
        kh, slot = self._slot(key)
        if slot in self.store and self.store[slot][0] != kh:
            raise ValueError("Truncated key slot collision detected in SparseMerkleTree")
        self.store[slot] = (kh, val)
        # Recompute cached path from leaf to root in O(depth)
        h = _h(b"\x00" + kh + _lp(val))
        prefix = slot
        self._cache[(0, prefix)] = h
        for level in range(1, self.depth + 1):
            parent = prefix >> 1
            left = self._cache.get((level - 1, parent << 1), self.defaults[level - 1])
            right = self._cache.get((level - 1, (parent << 1) | 1), self.defaults[level - 1])
            h = _h(b"\x01" + left + right)
            self._cache[(level, parent)] = h
            prefix = parent

    @property
    def root(self) -> bytes:
        return self._cache.get((self.depth, 0), self.defaults[self.depth])

    def prove(self, key: bytes) -> tuple[bytes | None, list[bytes]]:
        kh, slot = self._slot(key)
        entry = self.store.get(slot)
        val = entry[1] if (entry is not None and entry[0] == kh) else None
        sibs: list[bytes] = []
        prefix = slot
        for level in range(self.depth):
            sib_prefix = prefix ^ 1
            sibs.append(self._cache.get((level, sib_prefix), self.defaults[level]))
            prefix >>= 1
        return val, sibs

    def verify(self, key: bytes, val: bytes | None, sibs: list[bytes], root: bytes) -> bool:
        kh, slot = self._slot(key)
        h = self.defaults[0] if val is None else _h(b"\x00" + kh + _lp(val))
        for level, sib in enumerate(sibs):
            bit = (slot >> level) & 1
            h = _h(b"\x01" + h + sib) if bit == 0 else _h(b"\x01" + sib + h)
        return h == root


class HexaryMPT:
    """Hexary (16-way) Merkle Patricia Trie with real inclusion & non-inclusion proofs."""

    def __init__(self) -> None:
        self.kv: dict[str, bytes] = {}

    def put(self, key: bytes, val: bytes) -> None:
        self.kv[_h(key).hex()] = val

    def _build_node(self, items: list[tuple[str, bytes]], depth: int) -> dict:
        if not items:
            return {"type": "empty", "hash": _h(b"MPT_EMPTY")}
        if len(items) == 1:
            k, v = items[0]
            rem = k[depth:]
            h = _h(b"L" + _lp(rem.encode()) + _lp(v))
            return {"type": "leaf", "rem": rem, "val": v, "hash": h}

        buckets: list[list[tuple[str, bytes]]] = [[] for _ in range(16)]
        val_here: bytes | None = None
        for k, v in items:
            if depth == len(k):
                val_here = v
            else:
                buckets[int(k[depth], 16)].append((k, v))

        children = [self._build_node(b, depth + 1) for b in buckets]
        child_hashes = [c["hash"] for c in children]
        val_enc = b"\x00" if val_here is None else (b"\x01" + _lp(val_here))
        h = _h(b"B" + b"".join(child_hashes) + val_enc)
        return {"type": "branch", "children": children, "child_hashes": child_hashes, "val": val_here, "hash": h}

    @property
    def root(self) -> bytes:
        return self._build_node(list(self.kv.items()), 0)["hash"]

    def prove(self, key: bytes) -> dict:
        """Generate an inclusion or non-inclusion proof path from root to terminal node."""
        hk = _h(key).hex()
        node = self._build_node(list(self.kv.items()), 0)
        steps: list[dict] = []
        depth = 0
        while node["type"] == "branch":
            if depth == len(hk):
                return {"found": node["val"] is not None, "val": node["val"], "steps": steps, "terminal": {"type": "branch_val", "child_hashes": node["child_hashes"], "val": node["val"]}}
            nib = int(hk[depth], 16)
            steps.append({
                "nib": nib,
                "siblings": {i: node["child_hashes"][i] for i in range(16) if i != nib},
                "val": node["val"],
            })
            node = node["children"][nib]
            depth += 1

        if node["type"] == "empty":
            return {"found": False, "val": None, "steps": steps, "terminal": {"type": "empty"}}
        # Leaf node
        matched = (hk[depth:] == node["rem"])
        return {
            "found": matched,
            "val": node["val"] if matched else None,
            "steps": steps,
            "terminal": {"type": "leaf", "rem": node["rem"], "val": node["val"]},
        }

    @staticmethod
    def verify(key: bytes, expected_val: bytes | None, proof: dict, root: bytes) -> bool:
        """Verify either inclusion (expected_val is bytes) or non-inclusion (expected_val is None)."""
        hk = _h(key).hex()
        term = proof["terminal"]
        depth = len(proof["steps"])
        if term["type"] == "empty":
            if expected_val is not None:
                return False
            cur_hash = _h(b"MPT_EMPTY")
        elif term["type"] == "leaf":
            rem = term["rem"]
            val = term["val"]
            if expected_val is not None:
                if hk[depth:] != rem or val != expected_val:
                    return False
            else:
                if hk[depth:] == rem:
                    return False
            cur_hash = _h(b"L" + _lp(rem.encode()) + _lp(val))
        else:
            return False

        # Reconstruct root bottom-up
        for idx in range(depth - 1, -1, -1):
            st = proof["steps"][idx]
            nib = st["nib"]
            if int(hk[idx], 16) != nib:
                return False
            ch = [cur_hash if i == nib else st["siblings"][i] for i in range(16)]
            val_enc = b"\x00" if st["val"] is None else (b"\x01" + _lp(st["val"]))
            cur_hash = _h(b"B" + b"".join(ch) + val_enc)
        return cur_hash == root
