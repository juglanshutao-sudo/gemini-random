import unittest
from src.core import COHEN_2COLOR_TILES, JEANDEL_RAO_11, tile_stochastic_wang, verify_edge_matching, solve_wang_backtracking


class TestWangTiles(unittest.TestCase):
    def test_cohen_stochastic_tiling_matches_all_edges(self):
        g = tile_stochastic_wang(12, 16, COHEN_2COLOR_TILES, seed=101)
        self.assertTrue(verify_edge_matching(g, COHEN_2COLOR_TILES))

    def test_jeandel_rao_11_aperiodic_patch_matches(self):
        g = solve_wang_backtracking(6, 6, JEANDEL_RAO_11, seed=13)
        self.assertIsNotNone(g)
        self.assertTrue(verify_edge_matching(g, JEANDEL_RAO_11))


if __name__ == "__main__":
    unittest.main()
