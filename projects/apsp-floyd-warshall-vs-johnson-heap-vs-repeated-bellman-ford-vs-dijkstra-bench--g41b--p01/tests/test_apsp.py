import unittest
import numpy as np
from src.apsp import make_directed_graph, floyd_warshall, johnson_apsp, repeated_dijkstra, repeated_bellman_ford


class TestAPSP(unittest.TestCase):
    def test_non_negative_agreement(self):
        edges, adj = make_directed_graph(20, density=0.25, seed=3, allow_negative=False)
        d_fw = floyd_warshall(20, edges)
        d_j = johnson_apsp(20, edges, adj)
        d_d = repeated_dijkstra(20, adj)
        d_bf = repeated_bellman_ford(20, edges)
        np.testing.assert_allclose(d_fw, d_j, atol=1e-9)
        np.testing.assert_allclose(d_fw, d_d, atol=1e-9)
        np.testing.assert_allclose(d_fw, d_bf, atol=1e-9)

    def test_negative_edges_without_cycle(self):
        edges, adj = make_directed_graph(18, density=0.25, seed=4, allow_negative=True)
        d_fw = floyd_warshall(18, edges)
        d_j = johnson_apsp(18, edges, adj)
        d_bf = repeated_bellman_ford(18, edges)
        np.testing.assert_allclose(d_fw, d_j, atol=1e-8)
        np.testing.assert_allclose(d_fw, d_bf, atol=1e-8)


if __name__ == "__main__":
    unittest.main()
