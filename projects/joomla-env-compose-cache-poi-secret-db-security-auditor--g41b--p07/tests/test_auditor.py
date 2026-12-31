import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import _is_vuln_joomla, audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestJoomlaAuditor(unittest.TestCase):
    def test_samples(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)

    def test_multibranch_and_php_tag_and_cache(self):
        self.assertTrue(_is_vuln_joomla((5, 4, 11), False))
        self.assertFalse(_is_vuln_joomla((5, 4, 12), False))
        self.assertTrue(_is_vuln_joomla((5, 4, 12), True))
        self.assertTrue(_is_vuln_joomla((6, 2, 1), False))
        self.assertFalse(_is_vuln_joomla((6, 2, 2), False))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  joomla:\n    image: joomla:php8.2-apache\n    environment:\n      - JOOMLA_DB_PASSWORD=W9#kP3!mV7@xL2qN5b\n      - JOOMLA_CACHE_HANDLER=file\n",
                encoding="utf-8",
            )
            rids = {f["rule_id"] for f in audit_directory(p)}
            self.assertIn("JOOMLA-001", rids)
            self.assertIn("JOOMLA-006", rids)


if __name__ == "__main__":
    unittest.main()
