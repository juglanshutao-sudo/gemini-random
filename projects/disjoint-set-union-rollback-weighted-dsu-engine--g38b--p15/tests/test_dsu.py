import unittest
from src.dsu_engines import RollbackDSU, WeightedDSU


class TestDSU(unittest.TestCase):
    def test_rollback(self):
        dsu = RollbackDSU(6)
        dsu.union(0, 1)
        snap = dsu.snapshot()
        dsu.union(1, 2)
        dsu.union(3, 4)
        self.assertEqual(dsu.components, 3)
        self.assertEqual(dsu.find(0), dsu.find(2))
        dsu.rollback(snap)
        self.assertEqual(dsu.components, 5)
        self.assertNotEqual(dsu.find(0), dsu.find(2))
        self.assertEqual(dsu.find(0), dsu.find(1))

    def test_weighted_potential(self):
        wd = WeightedDSU(5)
        self.assertTrue(wd.relate(0, 1, 3.5))
        self.assertTrue(wd.relate(1, 2, -1.5))
        self.assertAlmostEqual(wd.difference(0, 2), 2.0)
        self.assertFalse(wd.relate(0, 2, 5.0))
