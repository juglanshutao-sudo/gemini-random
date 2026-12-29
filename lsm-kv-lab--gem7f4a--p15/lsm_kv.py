#!/usr/bin/env python3
"""LSM-KV Lab v3: Fixed tombstone resurrection, WAL tail truncation, manifest-before-WAL-truncate durability, CRC over lengths, and sparse-index range scan."""
import hashlib
import json
import math
import os
import struct
import zlib
from typing import Dict, Iterator, List, Optional, Tuple

TOMBSTONE = b"__LSM_TOMBSTONE__"


class BloomFilter:
    def __init__(self, expected_items: int = 1000, fp_rate: float = 0.01):
        n = max(1, expected_items)
        m = max(64, int(-n * math.log(fp_rate) / (math.log(2) ** 2)))
        self.num_bits = m
        self.num_hashes = max(1, int(round((m / n) * math.log(2))))
        self.bits = bytearray((m + 7) // 8)

    def _hashes(self, key: bytes) -> Iterator[int]:
        h1 = int.from_bytes(hashlib.blake2b(key, digest_size=8).digest(), "little")
        h2 = int.from_bytes(hashlib.sha256(key).digest()[:8], "little") | 1
        for i in range(self.num_hashes):
            yield (h1 + i * h2) % self.num_bits

    def add(self, key: bytes) -> None:
        for pos in self._hashes(key):
            self.bits[pos >> 3] |= 1 << (pos & 7)

    def might_contain(self, key: bytes) -> bool:
        for pos in self._hashes(key):
            if not (self.bits[pos >> 3] & (1 << (pos & 7))):
                return False
        return True

    def to_bytes(self) -> bytes:
        return struct.pack("<II", self.num_bits, self.num_hashes) + bytes(self.bits)

    @classmethod
    def from_bytes(cls, data: bytes) -> "BloomFilter":
        num_bits, num_hashes = struct.unpack("<II", data[:8])
        bf = cls.__new__(cls)
        bf.num_bits = num_bits
        bf.num_hashes = num_hashes
        bf.bits = bytearray(data[8:])
        return bf


class SSTable:
    MAGIC = b"LSM1"

    def __init__(self, path: str, level: int, table_id: int, min_key: bytes, max_key: bytes,
                 bloom: BloomFilter, sparse_index: List[Tuple[bytes, int]], data_end: int, file_size: int):
        self.path = path
        self.level = level
        self.table_id = table_id
        self.min_key = min_key
        self.max_key = max_key
        self.bloom = bloom
        self.sparse_index = sparse_index
        self.data_end = data_end
        self.file_size = file_size

    @classmethod
    def write_from_items(cls, path: str, level: int, table_id: int, items: List[Tuple[bytes, bytes]],
                         sparse_stride: int = 16) -> "SSTable":
        if not items:
            raise ValueError("Cannot write an empty SSTable")
        items.sort(key=lambda kv: kv[0])
        bloom = BloomFilter(max(16, len(items)), fp_rate=0.01)
        sparse_index: List[Tuple[bytes, int]] = []
        with open(path, "wb") as f:
            for idx, (k, v) in enumerate(items):
                offset = f.tell()
                if idx % sparse_stride == 0:
                    sparse_index.append((k, offset))
                bloom.add(k)
                f.write(struct.pack("<II", len(k), len(v)))
                f.write(k)
                f.write(v)
            data_end = f.tell()
            idx_offset = f.tell()
            f.write(struct.pack("<I", len(sparse_index)))
            for k, off in sparse_index:
                f.write(struct.pack("<IQ", len(k), off))
                f.write(k)
            bloom_offset = f.tell()
            bbytes = bloom.to_bytes()
            f.write(struct.pack("<I", len(bbytes)))
            f.write(bbytes)
            f.write(struct.pack("<QQQ", idx_offset, bloom_offset, data_end))
            f.write(cls.MAGIC)
        file_size = os.path.getsize(path)
        return cls(path, level, table_id, items[0][0], items[-1][0], bloom, sparse_index, data_end, file_size)

    @classmethod
    def open_existing(cls, path: str, level: int, table_id: int) -> "SSTable":
        file_size = os.path.getsize(path)
        if file_size < 28:
            raise ValueError(f"SSTable {path} is truncated ({file_size} bytes)")
        with open(path, "rb") as f:
            f.seek(file_size - 28)
            idx_offset, bloom_offset, data_end = struct.unpack("<QQQ", f.read(24))
            if f.read(4) != cls.MAGIC:
                raise ValueError(f"Corrupted SSTable magic in {path}")
            f.seek(idx_offset)
            (count,) = struct.unpack("<I", f.read(4))
            if count == 0:
                raise ValueError(f"Empty sparse index in {path}")
            sparse_index = []
            for _ in range(count):
                klen, off = struct.unpack("<IQ", f.read(12))
                sparse_index.append((f.read(klen), off))
            f.seek(bloom_offset)
            (blen,) = struct.unpack("<I", f.read(4))
            bloom = BloomFilter.from_bytes(f.read(blen))
            min_key = sparse_index[0][0]
            f.seek(sparse_index[-1][1])
            max_key = min_key
            while f.tell() < data_end:
                klen, vlen = struct.unpack("<II", f.read(8))
                k = f.read(klen)
                f.seek(vlen, os.SEEK_CUR)
                max_key = k
        return cls(path, level, table_id, min_key, max_key, bloom, sparse_index, data_end, file_size)

    def _seek_offset(self, key: bytes) -> Tuple[int, int]:
        lo, hi = 0, len(self.sparse_index) - 1
        start_off = 0
        while lo <= hi:
            mid = (lo + hi) // 2
            if self.sparse_index[mid][0] <= key:
                start_off = self.sparse_index[mid][1]
                lo = mid + 1
            else:
                hi = mid - 1
        end_off = self.sparse_index[lo][1] if lo < len(self.sparse_index) else self.data_end
        return start_off, end_off

    def get(self, key: bytes) -> Tuple[Optional[bytes], int]:
        if key < self.min_key or key > self.max_key:
            return None, 0
        if not self.bloom.might_contain(key):
            return None, 0
        start_off, end_off = self._seek_offset(key)
        bytes_read = 0
        with open(self.path, "rb") as f:
            f.seek(start_off)
            while f.tell() < end_off:
                hdr = f.read(8)
                bytes_read += 8
                klen, vlen = struct.unpack("<II", hdr)
                k = f.read(klen)
                bytes_read += klen
                if k == key:
                    v = f.read(vlen)
                    bytes_read += vlen
                    return v, bytes_read
                if k > key:
                    return None, bytes_read
                f.seek(vlen, os.SEEK_CUR)
        return None, bytes_read

    def iter_items(self, start_key: Optional[bytes] = None, end_key: Optional[bytes] = None) -> Iterator[Tuple[bytes, bytes, int]]:
        start_off = self._seek_offset(start_key)[0] if start_key is not None else 0
        with open(self.path, "rb") as f:
            f.seek(start_off)
            while f.tell() < self.data_end:
                klen, vlen = struct.unpack("<II", f.read(8))
                k = f.read(klen)
                v = f.read(vlen)
                bred = 8 + klen + vlen
                if end_key is not None and k > end_key:
                    break
                if start_key is None or k >= start_key:
                    yield k, v, bred


class LSMKVStore:
    """Durable LSM-Tree KV engine supporting 'leveled' and 'tiered' compaction."""

    def __init__(
        self,
        data_dir: str,
        memtable_limit_bytes: int = 32 * 1024,
        compaction_strategy: str = "leveled",
        level0_trigger: int = 4,
        level_size_multiplier: int = 4,
        fsync_wal: bool = False,
    ):
        assert compaction_strategy in ("leveled", "tiered")
        self.data_dir = data_dir
        self.memtable_limit_bytes = memtable_limit_bytes
        self.compaction_strategy = compaction_strategy
        self.level0_trigger = level0_trigger
        self.level_size_multiplier = level_size_multiplier
        self.fsync_wal = fsync_wal

        os.makedirs(self.data_dir, exist_ok=True)
        self.wal_path = os.path.join(self.data_dir, "wal.log")
        self.manifest_path = os.path.join(self.data_dir, "manifest.json")

        self.memtable: Dict[bytes, bytes] = {}
        self.memtable_bytes = 0
        self.levels: Dict[int, List[SSTable]] = {}
        self.next_table_id = 1

        self.logical_bytes_written = 0
        self.disk_bytes_written = 0
        self.disk_bytes_read = 0
        self.compaction_count = 0
        self.bloom_skips = 0
        self.sst_probes = 0

        self._load_manifest()
        self._recover_wal()
        self.wal_file = open(self.wal_path, "ab")

    def _load_manifest(self) -> None:
        if not os.path.exists(self.manifest_path):
            return
        with open(self.manifest_path, "r", encoding="utf-8") as f:
            m = json.load(f)
        self.next_table_id = m.get("next_table_id", 1)
        for lvl_str, entries in m.get("levels", {}).items():
            lvl = int(lvl_str)
            self.levels[lvl] = []
            for e in entries:
                path = os.path.join(self.data_dir, e["filename"])
                if os.path.exists(path):
                    self.levels[lvl].append(SSTable.open_existing(path, lvl, e["table_id"]))

    def _save_manifest(self) -> None:
        payload = {
            "next_table_id": self.next_table_id,
            "compaction_strategy": self.compaction_strategy,
            "levels": {
                str(lvl): [
                    {"table_id": t.table_id, "filename": os.path.basename(t.path)}
                    for t in tables
                ]
                for lvl, tables in sorted(self.levels.items())
                if tables
            },
        }
        tmp = self.manifest_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            f.flush()
            if self.fsync_wal:
                os.fsync(f.fileno())
        os.replace(tmp, self.manifest_path)

    def _put_memtable(self, key: bytes, value: bytes) -> None:
        prev = self.memtable.get(key)
        if prev is not None:
            self.memtable_bytes -= len(prev)
        else:
            self.memtable_bytes += len(key)
        self.memtable[key] = value
        self.memtable_bytes += len(value)

    def _recover_wal(self) -> None:
        if not os.path.exists(self.wal_path):
            return
        last_good_offset = 0
        file_size = os.path.getsize(self.wal_path)
        with open(self.wal_path, "rb") as f:
            while True:
                rec_start = f.tell()
                hdr = f.read(12)
                if len(hdr) < 12:
                    break
                crc, klen, vlen = struct.unpack("<III", hdr)
                k = f.read(klen)
                v = f.read(vlen)
                if len(k) != klen or len(v) != vlen:
                    break
                expected_crc = zlib.crc32(struct.pack("<II", klen, vlen) + k + v) & 0xFFFFFFFF
                if expected_crc != crc:
                    break
                self._put_memtable(k, v)
                last_good_offset = f.tell()
        # V2 fix: truncate any corrupted/partial tail so subsequent appends are not lost on next restart
        if last_good_offset < file_size:
            with open(self.wal_path, "r+b") as f:
                f.truncate(last_good_offset)

    def _append_wal(self, key: bytes, value: bytes) -> None:
        body = struct.pack("<II", len(key), len(value)) + key + value
        crc = zlib.crc32(body) & 0xFFFFFFFF
        rec = struct.pack("<I", crc) + body
        self.wal_file.write(rec)
        self.wal_file.flush()
        if self.fsync_wal:
            os.fsync(self.wal_file.fileno())
        self.disk_bytes_written += len(rec)

    def put(self, key: bytes, value: bytes) -> None:
        self.logical_bytes_written += len(key) + len(value)
        self._append_wal(key, value)
        self._put_memtable(key, value)
        if self.memtable_bytes >= self.memtable_limit_bytes:
            self.flush()

    def delete(self, key: bytes) -> None:
        self.put(key, TOMBSTONE)

    def flush(self) -> None:
        if not self.memtable:
            return
        tid = self.next_table_id
        self.next_table_id += 1
        path = os.path.join(self.data_dir, f"L0_{tid:06d}.sst")
        sst = SSTable.write_from_items(path, 0, tid, list(self.memtable.items()))
        self.disk_bytes_written += sst.file_size
        self.levels.setdefault(0, []).append(sst)
        self.memtable.clear()
        self.memtable_bytes = 0
        # V2 fix: persist manifest BEFORE truncating WAL so crash never drops flushed SSTable
        self._save_manifest()
        self.wal_file.close()
        with open(self.wal_path, "wb"):
            pass
        self.wal_file = open(self.wal_path, "ab")
        self._maybe_compact()

    def _merge_tables(self, tables_newest_first: List[SSTable], drop_tombstones: bool) -> List[Tuple[bytes, bytes]]:
        merged: Dict[bytes, bytes] = {}
        for t in reversed(tables_newest_first):
            for k, v, bred in t.iter_items():
                self.disk_bytes_read += bred
                merged[k] = v
        if drop_tombstones:
            return sorted((k, v) for k, v in merged.items() if v != TOMBSTONE)
        return sorted(merged.items(), key=lambda kv: kv[0])

    def _remove_tables(self, lvl: int, to_remove: List[SSTable]) -> None:
        rem_ids = {t.table_id for t in to_remove}
        self.levels[lvl] = [t for t in self.levels.get(lvl, []) if t.table_id not in rem_ids]
        for t in to_remove:
            if os.path.exists(t.path):
                os.remove(t.path)

    def _maybe_compact(self) -> None:
        if self.compaction_strategy == "tiered":
            self._compact_tiered()
        else:
            self._compact_leveled()

    def _compact_tiered(self) -> None:
        lvl = 0
        while len(self.levels.get(lvl, [])) >= self.level0_trigger:
            tables = list(self.levels[lvl])
            newest_first = list(reversed(tables))
            # V2 critical fix: check l >= lvl + 1 so tombstones are NEVER dropped while older tables remain in lvl+1 or deeper
            has_older_below = any(self.levels.get(l) for l in self.levels if l >= lvl + 1)
            items = self._merge_tables(newest_first, drop_tombstones=(not has_older_below))
            self._remove_tables(lvl, tables)
            if items:
                tid = self.next_table_id
                self.next_table_id += 1
                path = os.path.join(self.data_dir, f"L{lvl+1}_{tid:06d}.sst")
                sst = SSTable.write_from_items(path, lvl + 1, tid, items)
                self.disk_bytes_written += sst.file_size
                self.levels.setdefault(lvl + 1, []).append(sst)
            self.compaction_count += 1
            self._save_manifest()
            lvl += 1

    def _compact_leveled(self) -> None:
        if len(self.levels.get(0, [])) >= self.level0_trigger:
            l0_tables = list(self.levels[0])
            min_k = min(t.min_key for t in l0_tables)
            max_k = max(t.max_key for t in l0_tables)
            l1_tables = self.levels.get(1, [])
            overlapping_l1 = [t for t in l1_tables if not (t.max_key < min_k or t.min_key > max_k)]
            newest_first = list(reversed(l0_tables)) + list(reversed(overlapping_l1))
            has_deeper = any(self.levels.get(l) for l in self.levels if l > 1)
            items = self._merge_tables(newest_first, drop_tombstones=(not has_deeper))
            self._remove_tables(0, l0_tables)
            self._remove_tables(1, overlapping_l1)
            self._write_leveled_runs(1, items)
            self.compaction_count += 1
            self._save_manifest()

        lvl = 1
        while True:
            tables = self.levels.get(lvl, [])
            budget = self.memtable_limit_bytes * (self.level_size_multiplier ** lvl)
            total_bytes = sum(t.file_size for t in tables)
            if total_bytes <= budget or not tables:
                break
            # V3 improvement: pick minimal-overlap victim table (RocksDB style) instead of always tables[0]
            next_tables = self.levels.get(lvl + 1, [])
            victim = min(
                tables,
                key=lambda cand: sum(
                    t.file_size for t in next_tables if not (t.max_key < cand.min_key or t.min_key > cand.max_key)
                ),
            )
            overlapping = [t for t in next_tables if not (t.max_key < victim.min_key or t.min_key > victim.max_key)]
            has_deeper = any(self.levels.get(l) for l in self.levels if l > lvl + 1)
            items = self._merge_tables([victim] + list(reversed(overlapping)), drop_tombstones=(not has_deeper))
            self._remove_tables(lvl, [victim])
            self._remove_tables(lvl + 1, overlapping)
            self._write_leveled_runs(lvl + 1, items)
            self.compaction_count += 1
            self._save_manifest()
            lvl += 1

    def _write_leveled_runs(self, level: int, items: List[Tuple[bytes, bytes]]) -> None:
        if not items:
            return
        chunk: List[Tuple[bytes, bytes]] = []
        chunk_bytes = 0
        target = self.memtable_limit_bytes
        for k, v in items:
            chunk.append((k, v))
            chunk_bytes += len(k) + len(v) + 8
            if chunk_bytes >= target:
                self._emit_sst(level, chunk)
                chunk = []
                chunk_bytes = 0
        if chunk:
            self._emit_sst(level, chunk)
        self.levels[level].sort(key=lambda t: t.min_key)

    def _emit_sst(self, level: int, items: List[Tuple[bytes, bytes]]) -> None:
        tid = self.next_table_id
        self.next_table_id += 1
        path = os.path.join(self.data_dir, f"L{level}_{tid:06d}.sst")
        sst = SSTable.write_from_items(path, level, tid, items)
        self.disk_bytes_written += sst.file_size
        self.levels.setdefault(level, []).append(sst)

    def get(self, key: bytes) -> Optional[bytes]:
        if key in self.memtable:
            v = self.memtable[key]
            return None if v == TOMBSTONE else v
        for lvl in sorted(self.levels.keys()):
            tables = self.levels[lvl]
            scan_order = reversed(tables) if (lvl == 0 or self.compaction_strategy == "tiered") else tables
            for t in scan_order:
                if key < t.min_key or key > t.max_key:
                    continue
                if not t.bloom.might_contain(key):
                    self.bloom_skips += 1
                    continue
                self.sst_probes += 1
                v, bred = t.get(key)
                self.disk_bytes_read += bred
                if v is not None:
                    return None if v == TOMBSTONE else v
        return None

    def range_scan(self, start_key: bytes, end_key: bytes) -> List[Tuple[bytes, bytes]]:
        merged: Dict[bytes, bytes] = {}
        for lvl in sorted(self.levels.keys(), reverse=True):
            for t in self.levels[lvl]:
                if t.max_key < start_key or t.min_key > end_key:
                    continue
                for k, v, bred in t.iter_items(start_key=start_key, end_key=end_key):
                    self.disk_bytes_read += bred
                    merged[k] = v
        for k, v in self.memtable.items():
            if start_key <= k <= end_key:
                merged[k] = v
        return sorted((k, v) for k, v in merged.items() if v != TOMBSTONE)

    def disk_usage_bytes(self) -> int:
        total = 0
        for tables in self.levels.values():
            for t in tables:
                if os.path.exists(t.path):
                    total += os.path.getsize(t.path)
        if os.path.exists(self.wal_path):
            total += os.path.getsize(self.wal_path)
        return total

    def stats(self) -> Dict[str, object]:
        wa = (self.disk_bytes_written / self.logical_bytes_written) if self.logical_bytes_written else 0.0
        return {
            "strategy": self.compaction_strategy,
            "logical_bytes_written": self.logical_bytes_written,
            "disk_bytes_written": self.disk_bytes_written,
            "write_amplification": round(wa, 3),
            "disk_usage_bytes": self.disk_usage_bytes(),
            "disk_bytes_read": self.disk_bytes_read,
            "compaction_count": self.compaction_count,
            "bloom_skips": self.bloom_skips,
            "sst_probes": self.sst_probes,
            "levels": {str(k): len(v) for k, v in sorted(self.levels.items()) if v},
        }

    def close(self) -> None:
        if not self.wal_file.closed:
            self.wal_file.flush()
            self.wal_file.close()
