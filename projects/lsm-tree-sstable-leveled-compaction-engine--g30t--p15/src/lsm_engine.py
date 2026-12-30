"""On-Disk LSM-Tree Storage Engine (V2): Out-of-Band Tombstones, Atomic Compaction, Bloom Filters & L0->L1->L2 Leveling."""
import hashlib
import json
import os
import struct
import zlib
from typing import Dict, List, Optional, Tuple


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
    def write_table(cls, path: str, level: int, seq: int, items: List[Tuple[str, Optional[str], bool]], stride: int = 4) -> "SSTable":
        bloom = BloomFilter(m_bits=max(128, len(items) * 10), k_hashes=3)
        sparse: List[Tuple[str, int]] = []
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp_data = path + ".tmp"
        tmp_meta = path + ".meta.json.tmp"
        with open(tmp_data, "wb") as f:
            for idx, (k, v, is_del) in enumerate(items):
                bloom.add(k)
                if idx % stride == 0:
                    sparse.append((k, f.tell()))
                line = json.dumps([k, v, is_del], ensure_ascii=False).encode("utf-8") + b"\n"
                f.write(line)
            f.flush()
            os.fsync(f.fileno())
        meta = {
            "level": level, "seq": seq, "min_key": items[0][0], "max_key": items[-1][0],
            "m_bits": bloom.m_bits, "k_hashes": bloom.k_hashes, "bloom_hex": bloom.to_hex(),
            "sparse_index": sparse,
        }
        with open(tmp_meta, "w", encoding="utf-8") as mf:
            json.dump(meta, mf)
            mf.flush()
            os.fsync(mf.fileno())
        os.replace(tmp_data, path)
        os.replace(tmp_meta, path + ".meta.json")
        return cls(path, level, seq, items[0][0], items[-1][0], bloom, sparse)

    @classmethod
    def load_table(cls, path: str) -> "SSTable":
        with open(path + ".meta.json", "r", encoding="utf-8") as mf:
            meta = json.load(mf)
        bf = BloomFilter.from_hex(meta["bloom_hex"], meta["m_bits"], meta["k_hashes"])
        return cls(path, meta["level"], meta["seq"], meta["min_key"], meta["max_key"], bf, [tuple(x) for x in meta["sparse_index"]])

    def get_record(self, key: str) -> Optional[Tuple[Optional[str], bool]]:
        if key < self.min_key or key > self.max_key or not self.bloom.might_contain(key):
            return None
        offset = 0
        for sk, off in self.sparse_index:
            if sk <= key:
                offset = off
            else:
                break
        with open(self.path, "rb") as f:
            f.seek(offset)
            for raw in f:
                k, v, is_del = json.loads(raw.decode("utf-8"))
                if k == key:
                    return (v, bool(is_del))
                if k > key:
                    return None
        return None

    def iter_items(self) -> List[Tuple[str, Optional[str], bool]]:
        out = []
        with open(self.path, "rb") as f:
            for raw in f:
                k, v, is_del = json.loads(raw.decode("utf-8"))
                out.append((k, v, bool(is_del)))
        return out


class LSMTree:
    def __init__(self, data_dir: str, memtable_limit: int = 8, l0_compaction_trigger: int = 3, l1_max_tables: int = 3):
        self.data_dir = data_dir
        self.memtable_limit = memtable_limit
        self.l0_compaction_trigger = l0_compaction_trigger
        self.l1_max_tables = l1_max_tables
        os.makedirs(data_dir, exist_ok=True)
        self.wal_path = os.path.join(data_dir, "wal.log")
        self.memtable: Dict[str, Tuple[Optional[str], bool]] = {}
        self.levels: Dict[int, List[SSTable]] = {0: [], 1: [], 2: []}
        self.seq = 0
        self.stats = {"flushes": 0, "compactions": 0, "bloom_skips": 0}
        self._recover()

    def _append_wal(self, key: str, value: Optional[str], is_del: bool):
        payload = json.dumps([key, value, is_del], ensure_ascii=False).encode("utf-8")
        crc = zlib.crc32(payload) & 0xFFFFFFFF
        with open(self.wal_path, "ab") as f:
            f.write(struct.pack(">II", crc, len(payload)) + payload)

    def _recover(self):
        for fname in sorted(os.listdir(self.data_dir)):
            if fname.endswith(".sst"):
                t = SSTable.load_table(os.path.join(self.data_dir, fname))
                self.levels.setdefault(t.level, []).append(t)
                self.seq = max(self.seq, t.seq)
        for lvl in self.levels:
            self.levels[lvl].sort(key=lambda t: t.seq, reverse=True)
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
                    k, v, is_del = json.loads(payload.decode("utf-8"))
                    self.memtable[k] = (v, bool(is_del))

    def put(self, key: str, value: str):
        self._append_wal(key, value, False)
        self.memtable[key] = (value, False)
        if len(self.memtable) >= self.memtable_limit:
            self.flush()

    def delete(self, key: str):
        self._append_wal(key, None, True)
        self.memtable[key] = (None, True)
        if len(self.memtable) >= self.memtable_limit:
            self.flush()

    def flush(self):
        if not self.memtable:
            return
        self.seq += 1
        items = sorted((k, v, is_del) for k, (v, is_del) in self.memtable.items())
        path = os.path.join(self.data_dir, f"L0_{self.seq:06d}.sst")
        sst = SSTable.write_table(path, level=0, seq=self.seq, items=items)
        self.levels[0].insert(0, sst)
        self.memtable.clear()
        with open(self.wal_path, "wb") as wf:
            wf.flush()
            os.fsync(wf.fileno())
        self.stats["flushes"] += 1
        if len(self.levels[0]) >= self.l0_compaction_trigger:
            self.compact_level(0, 1)

    def compact_level(self, src_lvl: int, dst_lvl: int):
        if not self.levels[src_lvl]:
            return
        merged: Dict[str, Tuple[Optional[str], bool]] = {}
        sources = list(self.levels[src_lvl]) + list(self.levels[dst_lvl])
        sources.sort(key=lambda t: t.seq, reverse=True)
        for tbl in sources:
            for k, v, is_del in tbl.iter_items():
                if k not in merged:
                    merged[k] = (v, is_del)
        has_deeper = any(len(self.levels.get(lv, [])) > 0 for lv in self.levels if lv > dst_lvl)
        items = sorted((k, v, is_del) for k, (v, is_del) in merged.items() if not (not has_deeper and is_del))
        # Write replacement SSTable atomically BEFORE deleting obsolete source files
        new_tbl = None
        if items:
            self.seq += 1
            path = os.path.join(self.data_dir, f"L{dst_lvl}_{self.seq:06d}.sst")
            new_tbl = SSTable.write_table(path, level=dst_lvl, seq=self.seq, items=items)
        for tbl in sources:
            for p in (tbl.path, tbl.path + ".meta.json"):
                if os.path.exists(p):
                    os.remove(p)
        self.levels[src_lvl].clear()
        self.levels[dst_lvl] = [new_tbl] if new_tbl is not None else []
        self.stats["compactions"] += 1
        if dst_lvl == 1 and len(self.levels[1]) >= self.l1_max_tables:
            self.compact_level(1, 2)

    def get(self, key: str) -> Optional[str]:
        if key in self.memtable:
            v, is_del = self.memtable[key]
            return None if is_del else v
        for lvl in sorted(self.levels.keys()):
            for tbl in self.levels[lvl]:
                if not tbl.bloom.might_contain(key):
                    self.stats["bloom_skips"] += 1
                    continue
                rec = tbl.get_record(key)
                if rec is not None:
                    return None if rec[1] else rec[0]
        return None

    def range_scan(self, start_key: str, end_key: str) -> List[Tuple[str, str]]:
        merged: Dict[str, Tuple[Optional[str], bool]] = {}
        for k, rec in self.memtable.items():
            if start_key <= k <= end_key:
                merged[k] = rec
        for lvl in sorted(self.levels.keys()):
            for tbl in self.levels[lvl]:
                if tbl.max_key < start_key or tbl.min_key > end_key:
                    continue
                for k, v, is_del in tbl.iter_items():
                    if start_key <= k <= end_key and k not in merged:
                        merged[k] = (v, is_del)
        return sorted((k, v) for k, (v, is_del) in merged.items() if not is_del and v is not None)
