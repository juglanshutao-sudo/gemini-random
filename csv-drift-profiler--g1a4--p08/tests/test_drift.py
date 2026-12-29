import unittest, tempfile, pathlib, csv, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from csv_drift import profile_drift

class TestCsvDrift(unittest.TestCase):
    def test_outlier_does_not_mask_shift_evidently_1962(self):
        """Regression for evidently#1962: N(0,1) vs N(1,1) + single extreme outlier 1e7 MUST still trigger DRIFT."""
        rng = np.random.default_rng(123)
        base = rng.normal(0.0, 1.0, 2000)
        cand = rng.normal(1.0, 1.0, 2000)
        cand[0] = 1e7  # Extreme outlier!
        with tempfile.TemporaryDirectory() as td:
            b, c = pathlib.Path(td)/"b.csv", pathlib.Path(td)/"c.csv"
            with b.open("w", newline="") as f:
                w = csv.writer(f); w.writerow(["id", "score", "region"])
                for i, v in enumerate(base): w.writerow([i, f"{v:.5f}", "APAC" if i % 2 == 0 else "EU"])
            with c.open("w", newline="") as f:
                w = csv.writer(f); w.writerow(["id", "score", "region"])
                for i, v in enumerate(cand): w.writerow([i, f"{v:.5f}", "APAC" if i % 5 == 0 else "US"])
            rep = profile_drift(b, c, pk_col="id")
            self.assertFalse(rep["passed"])
            score_col = [x for x in rep["columns"] if x["column"] == "score"][0]
            self.assertEqual(score_col["status"], "DRIFT")
            self.assertGreater(score_col["psi"], 0.4)

if __name__ == "__main__":
    unittest.main()
