import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import eval_harness as eh

class TestEvalHarness(unittest.TestCase):
    def test_exact_mcnemar_and_regression_priority(self):
        # Worked example: +8 improved, 0 regressed -> exact p = 2 * 0.5^8 = 0.0078125
        self.assertAlmostEqual(eh.exact_mcnemar_pvalue(8, 0), 0.0078125, places=6)
        cases = [
            {"id": "c1", "reference": "Paris is the capital", "assertions": [{"type": "citations_grounded", "valid_ids": ["doc1"]}]},
            {"id": "c2", "reference": "42", "assertions": [{"type": "json_keys", "keys": ["answer"]}]},
        ]
        out_a = {"c1": "Paris [doc1]", "c2": "not json"}
        out_b = {"c1": "Paris [doc999]", "c2": '{"answer": 42}'}
        rep = eh.compare_runs(cases, out_a, out_b)
        self.assertEqual(rep["discordant_b_improved"], 1)
        self.assertEqual(rep["discordant_c_regressed"], 1)
        self.assertFalse(rep["regression_gate_passed"])
        self.assertEqual(rep["cases"][0]["status"], "REGRESSED")

if __name__ == "__main__":
    unittest.main()

class TestEvalHarnessV2(unittest.TestCase):
    def test_scientific_notation_and_empty_suite_gate(self):
        ok, _ = eh.evaluate_assertions("Result is 1e-4", [{"type": "numeric_tol", "expected": 0.0001, "tol": 1e-6}])
        self.assertTrue(ok)
        rep = eh.compare_runs([], {}, {})
        self.assertFalse(rep["regression_gate_passed"])
