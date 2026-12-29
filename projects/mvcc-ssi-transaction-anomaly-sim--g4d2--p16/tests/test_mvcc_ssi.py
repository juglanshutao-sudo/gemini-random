import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from mvcc_ssi import MVCCDatabase


class TestMVCCSSI(unittest.TestCase):
    def test_si_allows_write_skew_while_ssi_aborts_it(self):
        # Classic on-call doctors write skew: at least 1 doctor must remain on call (x + y >= 1)
        for iso, expect_both_commit in [("SI", True), ("SSI", False)]:
            db = MVCCDatabase({"doc_a": 1, "doc_b": 1})
            t1 = db.begin(iso)
            t2 = db.begin(iso)
            if db.read(t1, "doc_a") + db.read(t1, "doc_b") >= 2:
                db.write(t1, "doc_a", 0)
            if db.read(t2, "doc_a") + db.read(t2, "doc_b") >= 2:
                db.write(t2, "doc_b", 0)
            c1 = db.commit(t1)
            c2 = db.commit(t2)
            self.assertTrue(c1)
            self.assertEqual(c2, expect_both_commit)

    def test_si_blocks_lost_update(self):
        db = MVCCDatabase({"bal": 100})
        t1, t2 = db.begin("SI"), db.begin("SI")
        db.write(t1, "bal", db.read(t1, "bal") + 10)
        db.write(t2, "bal", db.read(t2, "bal") + 20)
        self.assertTrue(db.commit(t1))
        self.assertFalse(db.commit(t2))


if __name__ == "__main__":
    unittest.main()
