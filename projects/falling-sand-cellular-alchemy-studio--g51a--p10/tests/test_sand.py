import unittest
from src.sand_engine import FallingSandWorld, SAND, WATER, STONE, WOOD, FIRE


class TestFallingSand(unittest.TestCase):
    def test_sand_gravity_and_mass_conservation(self):
        w = FallingSandWorld(20, 20, seed=1)
        w.paint(10, 2, SAND, radius=2)
        initial = w.count(SAND)
        for _ in range(30):
            w.step()
        self.assertEqual(w.count(SAND), initial)
        self.assertTrue(any(w.grid[19][c] == SAND for c in range(20)))

    def test_fire_water_interaction(self):
        w = FallingSandWorld(12, 12, seed=2)
        w.grid[5][5] = FIRE
        w.grid[5][6] = WATER
        w.step()
        self.assertEqual(w.grid[5][5], 0)


if __name__ == "__main__":
    unittest.main()
