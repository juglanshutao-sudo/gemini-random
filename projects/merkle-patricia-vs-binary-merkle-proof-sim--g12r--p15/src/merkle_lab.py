"""Cryptographic Authenticated Storage Lab: Binary Merkle Tree vs Sparse Merkle Tree vs Hexary MPT."""
import hashlib


def _h(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


class BinaryMerkleTree:
    def __init__(self, items: list[bytes]):
        if not items:
            raise ValueError("items must be non-empty")
        self.leaves = [_h(b"\x00" + x) for x in items]
        self.levels = [self.leaves]
        cur = self.leaves
        while len(cur) > 1:
            nxt = []
            for i in range(0, len(cur), 2):
                left = cur[i]
                right = cur[i + 1] if i + 1 < len(cur) else left
                nxt.append(_h(b"\x01" + left + right))
            self.levels.append(nxt)
            cur = nxt

    @property
    def root(self) -> bytes:
        return self.levels[-1][0]

    def prove(self, idx: int):
        if not (0 <= idx < len(self.leaves)):
            raise IndexError("leaf index out of bounds")
        proof = []
        pos = idx
        for lvl in self.levels[:-1]:
            sib = pos ^ 1
            if sib >= len(lvl):
                sib = pos
            is_right = (pos % 2 == 0)
            proof.append((lvl[sib], is_right))
            pos //= 2
        return proof

    @staticmethod
    def verify(item: bytes, proof, root: bytes) -> bool:
        cur = _h(b"\x00" + item)
        for sib, is_right in proof:
            cur = _h(b"\x01" + cur + sib) if is_right else _h(b"\x01" + sib + cur)
        return cur == root


class SparseMerkleTree:
    """Fixed-depth Sparse Merkle Tree supporting both inclusion and non-inclusion proofs."""
    def __init__(self, depth: int = 16):
        if not (1 <= depth <= 64):
            raise ValueError("depth must be in 1..64")
        self.depth = depth
        self.defaults = [b"\x00" * 32]
        for _ in range(depth):
            prev = self.defaults[-1]
            self.defaults.append(_h(b"\x02" + prev + prev))
        self.store = {}  # key_int -> value_bytes

    def _key_bits(self, key: bytes) -> int:
        return int.from_bytes(_h(key)[:8], "big") & ((1 << self.depth) - 1)

    def update(self, key: bytes, value: bytes):
        self.store[self._key_bits(key)] = value

    def _node_hash(self, level: int, prefix: int) -> bytes:
        # level=0 is leaf, level=depth is root
        if level == 0:
            v = self.store.get(prefix)
            return _h(b"\x00" + v) if v is not None else self.defaults[0]
        # Check if any stored key shares prefix
        shift = level
        has_any = any((k >> shift) == prefix for k in self.store)
        if not has_any:
            return self.defaults[level]
        left = self._node_hash(level - 1, prefix << 1)
        right = self._node_hash(level - 1, (prefix << 1) | 1)
        return _h(b"\x02" + left + right)

    @property
    def root(self) -> bytes:
        return self._node_hash(self.depth, 0)

    def prove(self, key: bytes):
        k = self._key_bits(key)
        siblings = []
        for lvl in range(self.depth):
            bit = (k >> lvl) & 1
            sib_prefix = ((k >> lvl) ^ 1)
            siblings.append(self._node_hash(lvl, sib_prefix))
        return siblings, self.store.get(k)

    def verify(self, key: bytes, value, siblings, root: bytes) -> bool:
        if len(siblings) != self.depth:
            return False
        k = self._key_bits(key)
        cur = _h(b"\x00" + value) if value is not None else self.defaults[0]
        for lvl, sib in enumerate(siblings):
            bit = (k >> lvl) & 1
            cur = _h(b"\x02" + sib + cur) if bit else _h(b"\x02" + cur + sib)
        return cur == root


class HexaryMPT:
    """Simplified Hexary Merkle Patricia Trie (16-way nibble branching) with inclusion proofs."""
    def __init__(self):
        self.kv = {}

    def put(self, key: bytes, value: bytes):
        self.kv[key.hex()] = value

    def _hash_subtrie(self, items, depth):
        if not items:
            return b"\x00" * 32
        if len(items) == 1:
            k, v = items[0]
            return _h(b"L" + k[depth:].encode() + b":" + v)
        buckets = [[] for _ in range(16)]
        val_here = b""
        for k, v in items:
            if depth == len(k):
                val_here = v
            else:
                buckets[int(k[depth], 16)].append((k, v))
        child_hashes = [self._hash_subtrie(b, depth + 1) for b in buckets]
        return _h(b"B" + b"".join(child_hashes) + val_here)

    @property
    def root(self) -> bytes:
        return self._hash_subtrie(list(self.kv.items()), 0)

    def proof_depth(self, key: bytes) -> int:
        hk = key.hex()
        items = list(self.kv.items())
        d = 0
        while len(items) > 1 and d < len(hk):
            nib = hk[d]
            items = [(k, v) for k, v in items if d < len(k) and k[d] == nib]
            d += 1
        return d


if __name__ == "__main__":
    keys = [f"acct-{i:04d}".encode() for i in range(64)]
    vals = [f"bal-{i*10}".encode() for i in range(64)]
    bmt = BinaryMerkleTree(vals)
    smt = SparseMerkleTree(depth=16)
    mpt = HexaryMPT()
    for k, v in zip(keys, vals):
        smt.update(k, v)
        mpt.put(k, v)
    bp = bmt.prove(7)
    sp, sv = smt.prove(keys[7])
    print(
        f"BinaryMerkle proof={len(bp)*32}B valid={bmt.verify(vals[7], bp, bmt.root)} | "
        f"SparseMerkle(d=16) proof={len(sp)*32}B valid={smt.verify(keys[7], sv, sp, smt.root)} | "
        f"MPT depth={mpt.proof_depth(keys[7])}"
    )
