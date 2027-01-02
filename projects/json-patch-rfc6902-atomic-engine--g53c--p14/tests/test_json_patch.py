import unittest
from src.json_patch import apply_patch, diff_docs, resolve_pointer, PatchError


class TestJsonPatch(unittest.TestCase):
    def test_rfc6901_and_rfc6902_ops(self):
        doc = {"a/b": 1, "m~n": [10, 20]}
        self.assertEqual(resolve_pointer(doc, "/a~1b"), 1)
        out = apply_patch(doc, [
            {"op": "test", "path": "/a~1b", "value": 1},
            {"op": "add", "path": "/m~0n/-", "value": 30},
            {"op": "move", "from": "/a~1b", "path": "/renamed"},
        ])
        self.assertEqual(out, {"m~n": [10, 20, 30], "renamed": 1})
        self.assertEqual(doc["m~n"], [10, 20])  # original untouched

    def test_atomic_rollback_and_bool_eq(self):
        doc = {"x": 1}
        with self.assertRaises(PatchError):
            apply_patch(doc, [{"op": "test", "path": "/x", "value": True}])
        self.assertEqual(doc, {"x": 1})

    def test_diff_roundtrip(self):
        a = {"k": 1, "nested": {"a": 2, "b": 3}}
        b = {"k": 1, "nested": {"a": 9, "c": 4}}
        ops = diff_docs(a, b)
        self.assertEqual(apply_patch(a, ops), b)


if __name__ == "__main__":
    unittest.main()
