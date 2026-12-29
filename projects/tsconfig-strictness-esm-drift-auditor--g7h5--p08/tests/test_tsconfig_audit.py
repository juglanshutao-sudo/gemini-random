import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from tsconfig_audit import audit_tsconfig

class TestTsconfigAudit(unittest.TestCase):
    def test_detects_esm_drift_and_jsonc(self):
        ts = """
        {
          // legacy config
          "compilerOptions": {
            "module": "CommonJS",
            "moduleResolution": "node",
          }
        }
        """
        ids = {f["id"] for f in audit_tsconfig(ts, {"type": "module"})}
        self.assertTrue({"TS001", "TS002", "TS003", "TS004", "TS007"}.issubset(ids))

    def test_modern_strict_clean(self):
        ts = """
        {
          "compilerOptions": {
            "strict": true,
            "noUncheckedIndexedAccess": true,
            "module": "NodeNext",
            "moduleResolution": "NodeNext",
            "verbatimModuleSyntax": true,
            "skipLibCheck": true
          }
        }
        """
        self.assertEqual(audit_tsconfig(ts, {"type": "module"}), [])

if __name__ == "__main__":
    unittest.main()
