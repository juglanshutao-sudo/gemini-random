import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from merkle_lab import BinaryMerkleTree, SparseMerkleTree, HexaryMPT


class TestMerkleLab(unittest.TestCase):
    def test_binary_merkle_prevents_odd_leaf_duplication_collision(self):
        t3 = BinaryMerkleTree([b"a", b"b", b"c"])
        t4 = BinaryMerkleTree([b"a", b"b", b"c", b"c"])
        self.assertNotEqual(t3.root, t4.root)
        p = t3.prove(2)
        self.assertTrue(BinaryMerkleTree.verify(b"c", p, t3.root, 3))
        self.assertFalse(BinaryMerkleTree.verify(b"d", p, t3.root, 3))

    def test_smt_inclusion_non_inclusion_and_collision_guard(self):
        smt = SparseMerkleTree(depth=16)
        smt.update(b"alice", b"100")
        smt.update(b"bob", b"200")
        v, sibs = smt.prove(b"alice")
        self.assertEqual(v, b"100")
        self.assertTrue(smt.verify(b"alice", v, sibs, smt.root))
        v_abs, sibs_abs = smt.prove(b"charlie")
        self.assertIsNone(v_abs)
        self.assertTrue(smt.verify(b"charlie", None, sibs_abs, smt.root))

        # Collision detection on narrow depth=12
        smt12 = SparseMerkleTree(depth=12)
        smt12.update(b"k-9", b"v1")
        with self.assertRaises(ValueError):
            smt12.update(b"k-58", b"v2")

    def test_hexary_mpt_inclusion_and_non_inclusion_proofs(self):
        mpt = HexaryMPT()
        for i in range(40):
            mpt.put(f"acct-{i}".encode(), f"bal-{i}".encode())
        r = mpt.root
        p_inc = mpt.prove(b"acct-7")
        self.assertTrue(p_inc["found"])
        self.assertTrue(HexaryMPT.verify(b"acct-7", b"bal-7", p_inc, r))
        self.assertFalse(HexaryMPT.verify(b"acct-7", b"bal-999", p_inc, r))

        p_non = mpt.prove(b"acct-nonexistent")
        self.assertFalse(p_non["found"])
        self.assertTrue(HexaryMPT.verify(b"acct-nonexistent", None, p_non, r))


if __name__ == "__main__":
    unittest.main()
