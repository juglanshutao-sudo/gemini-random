import unittest
from src.dsu_engines import RollbackDSU, WeightedDSU


class TestDSU(unittest.TestCase):
    def test_rollback_and_bool_rejected(self):
        dsu = RollbackDSU(6)
        dsu.union(0, 1)
        snap = dsu.snapshot()
        dsu.union(1, 2)
        dsu.rollback(snap)
        self.assertEqual(dsu.components, 5)
        with self.assertRaises(ValueError):
            dsu.rollback(True)

    def test_weighted_potential_and_validation(self):
        wd = WeightedDSU(5)
        self.assertTrue(wd.relate(0, 1, 3.5))
        self.assertTrue(wd.relate(1, 2, -1.5))
        self.assertAlmostEqual(wd.difference(0, 2), 2.0)
        self.assertFalse(wd.relate(0, 2, 5.0))
        with self.assertRaises(IndexError):
            wd.find(True)
        with self.assertRaises(ValueError):
            wd.relate(0, 1, float("nan"))
