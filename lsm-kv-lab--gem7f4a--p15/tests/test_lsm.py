#!/usr/bin/env python3
import os
import tempfile
import unittest
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lsm_kv import LSMKVStore


class TestLSMKV(unittest.TestCase):
    def _run_crud_and_recovery(self, strategy: str):
        with tempfile.TemporaryDirectory() as td:
            db = LSMKVStore(td, memtable_limit_bytes=4096, compaction_strategy=strategy, level0_trigger=3)
            expected = {}
            for i in range(400):
                k = f"k{i:04d}".encode()
                v = f"val_{i}_".encode() + b"x" * 40
                db.put(k, v)
                expected[k] = v
            # Overwrites and deletes
            for i in range(0, 100, 2):
                k = f"k{i:04d}".encode()
                v = f"updated_{i}".encode()
                db.put(k, v)
                expected[k] = v
            for i in range(1, 100, 2):
                k = f"k{i:04d}".encode()
                db.delete(k)
                expected.pop(k, None)
            # Unflushed WAL write for crash recovery test
            db.put(b"wal_survivor", b"survived_crash")
            expected[b"wal_survivor"] = b"survived_crash"
            db.close()

            # Reopen and verify full durability + WAL recovery
            db2 = LSMKVStore(td, memtable_limit_bytes=4096, compaction_strategy=strategy, level0_trigger=3)
            for i in range(400):
                k = f"k{i:04d}".encode()
                self.assertEqual(db2.get(k), expected.get(k))
            self.assertEqual(db2.get(b"wal_survivor"), b"survived_crash")
            # Range scan
            scanned = db2.range_scan(b"k0010", b"k0020")
            exp_scan = sorted((k, v) for k, v in expected.items() if b"k0010" <= k <= b"k0020")
            self.assertEqual(scanned, exp_scan)
            db2.close()

    def test_leveled_durability_and_scan(self):
        self._run_crud_and_recovery("leveled")

    def test_tiered_durability_and_scan(self):
        self._run_crud_and_recovery("tiered")



    def test_wal_tail_truncation_and_subsequent_writes(self):
        with tempfile.TemporaryDirectory() as td:
            db = LSMKVStore(td, memtable_limit_bytes=65536, compaction_strategy="tiered")
            db.put(b"a", b"1")
            db.put(b"b", b"2")
            db.close()
            # Append corrupted tail bytes
            with open(os.path.join(td, "wal.log"), "ab") as wf:
                wf.write(b"\xde\xad\xbe\xef\x05\x00")
            db2 = LSMKVStore(td, memtable_limit_bytes=65536, compaction_strategy="tiered")
            self.assertEqual(db2.get(b"a"), b"1")
            self.assertEqual(db2.get(b"b"), b"2")
            db2.put(b"c", b"3")
            db2.close()
            # Third reopen must retain c (proving corrupted tail was truncated)
            db3 = LSMKVStore(td, memtable_limit_bytes=65536, compaction_strategy="tiered")
            self.assertEqual(db3.get(b"c"), b"3")
            db3.close()

    def test_fuzz_no_tombstone_resurrection(self):
        import random
        for strategy in ("tiered", "leveled"):
            with tempfile.TemporaryDirectory() as td:
                db = LSMKVStore(td, memtable_limit_bytes=2048, compaction_strategy=strategy, level0_trigger=3)
                rng = random.Random(1234)
                model = {}
                for step in range(1500):
                    k = f"k{rng.randrange(120):03d}".encode()
                    if rng.random() < 0.35:
                        db.delete(k)
                        model.pop(k, None)
                    else:
                        v = f"v{step}".encode() + b"z" * 24
                        db.put(k, v)
                        model[k] = v
                for i in range(120):
                    k = f"k{i:03d}".encode()
                    self.assertEqual(db.get(k), model.get(k), f"{strategy} mismatch on {k}")
                db.close()

if __name__ == "__main__":
    unittest.main()
