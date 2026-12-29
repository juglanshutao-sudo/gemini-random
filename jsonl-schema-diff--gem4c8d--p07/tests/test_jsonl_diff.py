import unittest
from jsonl_diff import diff_schemas


class TestJsonlDiff(unittest.TestCase):
    def test_detects_type_drift_removal_and_nested_object_drift(self):
        base = [
            '{"id": 1, "price": 12.5, "user": {"id": 10, "tags": ["pro"]}}',
            '{"id": 2, "price": 9.0, "user": {"id": 11, "tags": ["free"]}}',
        ]
        curr = [
            '{"id": "3", "user": {"id": "oops", "tags": [123]}}',
            '{"id": "4", "user": {"id": "bad", "tags": [456]}}',
        ]
        rep = diff_schemas(base, curr)
        self.assertEqual(rep["status"], "FAIL")
        kinds = {(c["kind"], c["field"]) for c in rep["breaking_changes"]}
        self.assertIn(("FIELD_REMOVED", "price"), kinds)
        self.assertIn(("TYPE_DRIFT", "id"), kinds)
        self.assertIn(("TYPE_DRIFT", "user.id"), kinds)
        self.assertIn(("TYPE_DRIFT", "user.tags"), kinds)

    def test_additive_change_passes(self):
        base = ['{"id": 1, "name": "a"}']
        curr = ['{"id": 2, "name": "b", "extra": true}']
        rep = diff_schemas(base, curr)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(len(rep["non_breaking_changes"]), 1)


if __name__ == "__main__":
    unittest.main()
