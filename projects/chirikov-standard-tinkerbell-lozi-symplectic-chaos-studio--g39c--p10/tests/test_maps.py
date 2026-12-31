import unittest
from src.symplectic_maps import chirikov_orbit, chirikov_jacobian_det, tinkerbell_orbit, lozi_orbit


class TestSymplecticMaps(unittest.TestCase):
    def test_orbits_and_symplectic(self):
        self.assertAlmostEqual(chirikov_jacobian_det(1.23, K=1.5), 1.0, places=12)
        self.assertEqual(chirikov_orbit(0.5, 1.0, steps=200).shape, (200, 2))
        self.assertEqual(tinkerbell_orbit(steps=300).shape, (300, 2))
        self.assertEqual(lozi_orbit(steps=300).shape, (300, 2))
