import unittest
from json_repair import repair_json, validate_schema

class TestJsonRepairV3(unittest.TestCase):
    def test_preserves_string_contents_apostrophes_and_prose_brackets(self):
        raw = 'Here is [note] output: {"status": "True story, False alarm, None left", "msg": "Don\'t worry, it\'s fine", "txt": "hello, }", flag: True,}'
        rep = repair_json(raw)
        self.assertTrue(rep["ok"], rep)
        self.assertEqual(rep["data"]["status"], "True story, False alarm, None left")
        self.assertEqual(rep["data"]["msg"], "Don't worry, it's fine")
        self.assertEqual(rep["data"]["txt"], "hello, }")
        self.assertTrue(rep["data"]["flag"])

    def test_enum_rejects_bool_for_int(self):
        errs = validate_schema(True, {"enum": [1, 2]})
        self.assertEqual(len(errs), 1)
