"""On-Disk LSM-Tree Storage Engine with CRC32 WAL, Bloom Filters, Sparse Index, Range Scan & Leveled Compaction."""
import hashlib
import json
import os
import struct
import zlib
from typing import Dict, List, Optional, Tuple

TOMBSTONE = "__LSM_TOMBSTONE__"


class BloomFilter:
    def __init__(self, m_bits: int = 256, k_hashes: int = 3, bits: Optional[bytearray] = None):
        self.m_bits = m_bits
        self.k_hashes = k_hashes
        self.bits = bits if bits is not None else bytearray((m_bits + 7) // 8)

    def _positions(self, key: str):
        h1 = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)
        h2 = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16) or 1
        return [(h1 + i * h2) % self.m_bits for i in range(self.k_hashes)]

    def add(self, key: str):
        for pos in self._positions(key):
            self.bits[pos >> 3] |= (1 << (pos & 7))

    def might_contain(self, key: str) -> bool:
        return all((self.bits[pos >> 3] >> (pos & 7)) & 1 for pos in self._positions(key))

    def to_hex(self) -> str:
        return self.bits.hex()

    @classmethod
    def from_hex(cls, hex_s: str, m_bits: int = 256, k_hashes: int = 3):
        return cls(m_bits=m_bits, k_hashes=k_hashes, bits=bytearray.fromhex(hex_s))


class SSTable:
    def __init__(self, path: str, level: int, seq: int, min_key: str, max_key: str, bloom: BloomFilter, sparse_index: List[Tuple[str, int]]):
        self.path = path
        self.level = level
        self.seq = seq
        self.min_key = min_key
        self.max_key = max_key
        self.bloom = bloom
        self.sparse_index = sparse_index

    @classmethod
    def write_table(cls, path: str, level: int, seq: int, items: List[Tuple[str, str]], stride: int = 4) -> "SSTable":
        bloom = BloomFilter(m_bits=max(128, len(items) * 10), k_hashes=3)
        sparse: List[Tuple[str, int]] = []
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            for idx, (k, v) in enumerate(items):
                bloom.add(k)
                if idx % stride == 0:
                    sparse.append((k, f.tell()))
                line = json.dumps([k, v], ensure_ascii=False).encode("utf-8") + b"\n"
                f.write(line)
        meta = {
            "level": level, "seq": seq, "min_key": items[0][0], "max_key": items[-1][0],
            "m_bits": bloom.m_bits, "k_hashes": bloom.k_hashes, "bloom_hex": bloom.to_hex(),
            "sparse_index": sparse,
        }
        with open(path + ".meta.json", "w", encoding="utf-8") as mf:
            json.dump(meta, mf)
        return cls(path, level, seq, items[0][0], items[-1][0], bloom, sparse)

    @classmethod
    def load_table(cls, path: str) -> "SSTable":
        with open(path + ".meta.json", "r", encoding="utf-8") as mf:
            meta = json.load(mf)
        bf = BloomFilter.from_hex(meta["bloom_hex"], meta["m_bits"], meta["k_hashes"])
        return cls(path, meta["level"], meta["seq"], meta["min_key"], meta["max_key"], bf, [tuple(x) for x in meta["sparse_index"]])

    def get(self, key: str) -> Optional[str]:
        if key < self.min_key or key > self.max_key or not self.bloom.might_contain(key):
            return None
        # Binary search sparse index for starting byte offset
        offset = 0
        for sk, off in self.sparse_index:
            if sk <= key:
                offset = off
            else:
                break
        with open(self.path, "rb") as f:
            f.seek(offset)
            for raw in f:
                k, v = json.loads(raw.decode("utf-8"))
                if k == key:
                    return v
                if k > key:
                    return None
        return None

    def iter_items(self) -> List[Tuple[str, str]]:
        out = []
        with open(self.path, "rb") as f:
            for raw in f:
                k, v = json.loads(raw.decode("utf-8"))
                out.append((k, v))
        return out


class LSMTree:
    def __init__(self, data_dir: str, memtable_limit: int = 8, l0_compaction_trigger: int = 3):
        self.data_dir = data_dir
        self.memtable_limit = memtable_limit
        self.l0_compaction_trigger = l0_compaction_trigger
        os.makedirs(data_dir, exist_ok=True)
        self.wal_path = os.path.join(data_dir, "wal.log")
        self.memtable: Dict[str, str] = {}
        self.levels: Dict[int, List[SSTable]] = {0: [], 1: [], 2: []}
        self.seq = 0
        self.stats = {"flushes": 0, "compactions": 0, "bloom_skips": 0}
        self._recover()

    def _append_wal(self, key: str, value: str):
        payload = json.dumps([key, value], ensure_ascii=False).encode("utf-8")
        crc = zlib.crc32(payload) & 0xFFFFFFFF
        with open(self.wal_path, "ab") as f:
            f.write(struct.pack(">II", crc, len(payload)) + payload)

    def _recover(self):
        # Load existing SSTables
        for fname in sorted(os.listdir(self.data_dir)):
            if fname.endswith(".sst"):
                t = SSTable.load_table(os.path.join(self.data_dir, fname))
                self.levels.setdefault(t.level, []).append(t)
                self.seq = max(self.seq, t.seq)
        for lvl in self.levels:
            self.levels[lvl].sort(key=lambda t: t.seq, reverse=True)
        # Replay CRC32-verified WAL
        if os.path.exists(self.wal_path):
            with open(self.wal_path, "rb") as f:
                while True:
                    hdr = f.read(8)
                    if len(hdr) < 8:
                        break
                    crc, length = struct.unpack(">II", hdr)
                    payload = f.read(length)
                    if len(payload) < length or (zlib.crc32(payload) & 0xFFFFFFFF) != crc:
                        break
                    k, v = json.loads(payload.decode("utf-8"))
                    self.memtable[k] = v

    def put(self, key: str, value: str):
        self._append_wal(key, value)
        self.memtable[key] = value
        if len(self.memtable) >= self.memtable_limit:
            self.flush()

    def delete(self, key: str):
        self.put(key, TOMBSTONE)

    def flush(self):
        if not self.memtable:
            return
        self.seq += 1
        items = sorted(self.memtable.items(), key=lambda kv: kv[0])
        path = os.path.join(self.data_dir, f"L0_{self.seq:06d}.sst")
        sst = SSTable.write_table(path, level=0, seq=self.seq, items=items)
        self.levels[0].insert(0, sst)
        self.memtable.clear()
        if os.path.exists(self.wal_path):
            open(self.wal_path, "wb").close()
        self.stats["flushes"] += 1
        if len(self.levels[0]) >= self.l0_compaction_trigger:
            self.compact_l0_to_l1()

    def compact_l0_to_l1(self):
        if not self.levels[0]:
            return
        # Merge newest-first across L0 and L1; drop tombstones when no L2 tables exist
        merged: Dict[str, str] = {}
        sources = list(self.levels[0]) + list(self.levels[1])
        sources.sort(key=lambda t: t.seq, reverse=True)
        for tbl in sources:
            for k, v in tbl.iter_items():
                if k not in merged:
                    merged[k] = v
        drop_tombstones = len(self.levels[2]) == 0
        items = sorted((k, v) for k, v in merged.items() if not (drop_tombstones and v == TOMBSTONE))
        for tbl in sources:
            for p in (tbl.path, tbl.path + ".meta.json"):
                if os.path.exists(p):
                    os.remove(p)
        self.levels[0].clear()
        self.levels[1].clear()
        if items:
            self.seq += 1
            path = os.path.join(self.data_dir, f"L1_{self.seq:06d}.sst")
            self.levels[1].append(SSTable.write_table(path, level=1, seq=self.seq, items=items))
        self.stats["compactions"] += 1

    def get(self, key: str) -> Optional[str]:
        if key in self.memtable:
            v = self.memtable[key]
            return None if v == TOMBSTONE else v
        for lvl in sorted(self.levels.keys()):
            for tbl in self.levels[lvl]:
                if not tbl.bloom.might_contain(key):
                    self.stats["bloom_skips"] += 1
                    continue
                v = tbl.get(key)
                if v is not None:
                    return None if v == TOMBSTONE else v
        return None

    def range_scan(self, start_key: str, end_key: str) -> List[Tuple[str, str]]:
        merged: Dict[str, str] = {}
        for k, v in self.memtable.items():
            if start_key <= k <= end_key:
                merged[k] = v
        for lvl in sorted(self.levels.keys()):
            for tbl in self.levels[lvl]:
                if tbl.max_key < start_key or tbl.min_key > end_key:
                    continue
                for k, v in tbl.iter_items():
                    if start_key <= k <= end_key and k not in merged:
                        merged[k] = v
        return sorted((k, v) for k, v in merged.items() if v != TOMBSTONE)
