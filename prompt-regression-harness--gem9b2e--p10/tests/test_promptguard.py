import unittest
import promptguard


class TestPromptGuard(unittest.TestCase):
    def test_suite_pass_and_regression_detection(self):
        cases = [
            {
                "id": "json_ok",
                "candidate_output": '{"summary":"fast build","score":95}',
                "baseline_output": '{"summary":"fast build","score":94}',
                "json_schema": {"required": ["summary", "score"], "types": {"summary": "str", "score": "int"}},
                "min_token_f1": 0.6,
            },
            {
                "id": "json_fail_bool_and_drift",
                "candidate_output": '{"summary":"unrelated text","score":true}',
                "baseline_output": "fast build score ninety five",
                "json_schema": {"required": ["summary", "score"], "types": {"summary": "str", "score": "float"}},
                "min_token_f1": 0.5,
            },
        ]
        rep = promptguard.evaluate_suite(cases)
        self.assertEqual(rep["passed"], 1)
        self.assertEqual(rep["failed"], 1)
        self.assertIn("PromptGuard Regression Scorecard", promptguard.render_html(rep))

    def test_cjk_token_f1_nan_and_empty_baseline(self):
        self.assertEqual(promptguard.token_f1("你好世界", "再见朋友"), 0.0)
        self.assertGreater(promptguard.token_f1("人工智能实验室", "人工智能研究实验室"), 0.7)
        errs_nan = promptguard.validate_json_contract('{"x": NaN}', {"types": {"x": "float"}})
        self.assertTrue(len(errs_nan) >= 1)
        rep = promptguard.evaluate_suite([
            {"id": "empty_base", "candidate_output": "hello", "baseline_output": "", "min_token_f1": 0.5, "must_match": ["[bad"]}
        ])
        self.assertEqual(rep["failed"], 1)


if __name__ == "__main__":
    unittest.main()
