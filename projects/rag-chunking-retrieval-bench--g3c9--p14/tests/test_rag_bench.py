import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rag_bench import run_benchmark


class TestRAGBench(unittest.TestCase):
    def test_hybrid_rrf_high_mrr(self):
        rep = run_benchmark()
        rrf_rows = [r for r in rep["results"] if r["retriever"] == "hybrid_rrf"]
        self.assertEqual(len(rrf_rows), 3)
        for r in rrf_rows:
            self.assertGreaterEqual(r["mrr_at_5"], 0.85)
            self.assertEqual(r["recall_at_5"], 1.0)


if __name__ == "__main__":
    unittest.main()
