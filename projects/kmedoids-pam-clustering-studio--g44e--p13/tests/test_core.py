"""Unit tests for P13 K-Medoids (PAM) Clustering Studio."""
import unittest

from src.core import pam_cluster


class TestPAMClustering(unittest.TestCase):
    def test_well_separated_clusters_and_outlier_robustness(self):
        pts = [
            (0.0, 0.0), (0.2, 0.1), (-0.1, 0.2), (0.1, -0.1),
            (10.0, 10.0), (10.2, 9.9), (9.8, 10.1), (10.1, 10.2),
            (35.0, 35.0),  # moderate outlier: pulls K-Means centroid by +5.0, but PAM medoid stays anchored
        ]
        res = pam_cluster(pts, k=2, metric="l1")
        self.assertEqual(len(res["medoids"]), 2)
        self.assertNotIn(8, res["medoids"])
        self.assertEqual(len(set(res["labels"][:4])), 1)
        self.assertEqual(len(set(res["labels"][4:8])), 1)
        self.assertNotEqual(res["labels"][0], res["labels"][4])
        self.assertGreater(res["silhouette"], 0.6)

    def test_cosine_and_validation(self):
        pts = [(1.0, 0.0), (2.0, 0.1), (0.0, 1.0), (0.1, 2.0)]
        res = pam_cluster(pts, k=2, metric="cosine")
        self.assertEqual(res["labels"][0], res["labels"][1])
        self.assertEqual(res["labels"][2], res["labels"][3])
        with self.assertRaises(TypeError):
            pam_cluster(pts, k=True)
        with self.assertRaises(ValueError):
            pam_cluster([(float("nan"), 1.0)], k=1)


    def test_duplicate_points_no_crash(self):
        res = pam_cluster([(0.0, 0.0)] * 5, k=3, metric="l2")
        self.assertEqual(res["silhouette"], 0.0)


if __name__ == "__main__":
    unittest.main()
