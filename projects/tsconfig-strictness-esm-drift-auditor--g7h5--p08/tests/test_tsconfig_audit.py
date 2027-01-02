import unittest, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from tsconfig_audit import audit_tsconfig, strip_jsonc

class TestTsconfigAudit(unittest.TestCase):
    def test_preserves_comma_brace_inside_strings_and_catches_strict_override(self):
        raw = '{"note": "x,}", "compilerOptions": {"strict": true, "strictNullChecks": false,},}'
        parsed = json.loads(strip_jsonc(raw))
        self.assertEqual(parsed["note"], "x,}")
        ids = {f["id"] for f in audit_tsconfig(raw, {"type": "module"})}
        self.assertTrue({"TS009", "TS003"}.issubset(ids))
        self.assertEqual(audit_tsconfig("[]")[0]["id"], "TS000")

if __name__ == "__main__":
    unittest.main()
