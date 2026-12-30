import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from merkle_lab import BinaryMerkleTree, SparseMerkleTree, HexaryMPT


class TestMerkleLab(unittest.TestCase):
    def test_binary_merkle_inclusion_and_tamper(self):
        items = [f"tx-{i}".encode() for i in range(13)]
        t = BinaryMerkleTree(items)
        proof = t.prove(5)
        self.assertTrue(t.verify(items[5], proof, t.root))
        self.assertFalse(t.verify(b"tampered", proof, t.root))

    def test_sparse_merkle_inclusion_and_non_inclusion(self):
        smt = SparseMerkleTree(depth=12)
        smt.update(b"alice", b"100")
        smt.update(b"bob", b"200")
        root = smt.root
        sibs, val = smt.prove(b"alice")
        self.assertEqual(val, b"100")
        self.assertTrue(smt.verify(b"alice", val, sibs, root))
        # Non-inclusion proof for absent key
        sibs_abs, val_abs = smt.prove(b"charlie")
        self.assertIsNone(val_abs)
        self.assertTrue(smt.verify(b"charlie", None, sibs_abs, root))

    def test_mpt_deterministic_root(self):
        m1, m2 = HexaryMPT(), HexaryMPT()
        for k, v in [(b"a", b"1"), (b"b", b"2"), (b"c", b"3")]:
            m1.put(k, v)
        for k, v in [(b"c", b"3"), (b"a", b"1"), (b"b", b"2")]:
            m2.put(k, v)
        self.assertEqual(m1.root, m2.root)


if __name__ == "__main__":
    unittest.main()
