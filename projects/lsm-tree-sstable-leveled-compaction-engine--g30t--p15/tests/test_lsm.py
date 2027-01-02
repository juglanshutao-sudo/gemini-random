import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from lsm_engine import LSMTree


class TestLSMTree(unittest.TestCase):
    def test_put_overwrite_delete_compaction_and_literal_tombstone_string(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = LSMTree(tmp, memtable_limit=4, l0_compaction_trigger=2)
            for i in range(12):
                db.put(f"k{i:02d}", f"v{i}")
            db.put("k02", "v2_updated")
            db.put("k_literal", "__LSM_TOMBSTONE__")  # Must NOT collide with out-of-band delete
            db.delete("k05")
            db.put("k99", "wal_only_val")
            self.assertEqual(db.get("k02"), "v2_updated")
            self.assertEqual(db.get("k_literal"), "__LSM_TOMBSTONE__")
            self.assertIsNone(db.get("k05"))
            self.assertGreaterEqual(db.stats["compactions"], 1)
            db2 = LSMTree(tmp, memtable_limit=4, l0_compaction_trigger=2)
            self.assertEqual(db2.get("k99"), "wal_only_val")
            self.assertEqual(db2.get("k_literal"), "__LSM_TOMBSTONE__")
            self.assertIsNone(db2.get("k05"))
            rng = db2.range_scan("k01", "k06")
            self.assertEqual([k for k, _ in rng], ["k01", "k02", "k03", "k04", "k06"])


if __name__ == "__main__":
    unittest.main()
