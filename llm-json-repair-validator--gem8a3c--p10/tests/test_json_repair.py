import unittest
from json_repair import repair_json, validate_schema

class TestJsonRepair(unittest.TestCase):
    def test_repairs_fenced_broken_llm_json(self):
        raw = """Here is the response:
```json
{
  name: 'Gemini',
  active: True,
  tags: ['ai', 'lab',],
  score: 99,
"""
        rep = repair_json(raw)
        self.assertTrue(rep["ok"])
        self.assertEqual(rep["data"]["name"], "Gemini")
        self.assertTrue(rep["data"]["active"])
        self.assertEqual(rep["data"]["tags"], ["ai", "lab"])
        errs = validate_schema(rep["data"], {
            "type": "object",
            "required": ["name", "active", "score"],
            "properties": {"name": {"type": "string"}, "active": {"type": "boolean"}, "score": {"type": "integer"}},
        })
        self.assertEqual(errs, [])
