import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from mvcc_ssi import MVCCDatabase


class TestMVCCSSIV2(unittest.TestCase):
    def test_si_vs_ssi_write_skew(self):
        for iso, expect_both in [("SI", True), ("SSI", False)]:
            db = MVCCDatabase({"doc_a": 1, "doc_b": 1})
            t1, t2 = db.begin(iso), db.begin(iso)
            if db.read(t1, "doc_a") + db.read(t1, "doc_b") >= 2: db.write(t1, "doc_a", 0)
            if db.read(t2, "doc_a") + db.read(t2, "doc_b") >= 2: db.write(t2, "doc_b", 0)
            self.assertTrue(db.commit(t1))
            self.assertEqual(db.commit(t2), expect_both)

    def test_invalid_isolation_and_abort_cleanup(self):
        db = MVCCDatabase({"x": 1, "z": 1})
        with self.assertRaises(ValueError):
            db.begin("INVALID")
        t1, t2 = db.begin("SSI"), db.begin("SSI")
        db.read(t1, "x"); db.write(t1, "x", 2)
        db.read(t2, "x"); db.write(t2, "x", 3)
        self.assertTrue(db.commit(t1))
        self.assertFalse(db.commit(t2))
        self.assertNotIn(t2.tx_id, db.siread_locks.get("x", set()))


if __name__ == "__main__":
    unittest.main()
