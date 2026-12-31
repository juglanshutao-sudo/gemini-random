import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import _is_vuln_osticket, audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestOsTicketAuditor(unittest.TestCase):
    def test_samples(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)

    def test_multibranch_and_https(self):
        self.assertTrue(_is_vuln_osticket((1, 17, 7), False))
        self.assertFalse(_is_vuln_osticket((1, 17, 8), False))
        self.assertTrue(_is_vuln_osticket((1, 18, 3), False))
        self.assertFalse(_is_vuln_osticket((1, 18, 4), False))
        self.assertTrue(_is_vuln_osticket((1, 17, 8), True))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  osticket:\n    image: devinsolutions/osticket:1.18.3\n    environment:\n      - INSTALL_SECRET=W9#kP3!mV7@xL2qN5b\n      - MYSQL_PASSWORD=Q8#mL2!vK7@xP4nB9c\n      - FORCE_HTTPS=false\n",
                encoding="utf-8",
            )
            rids = {f["rule_id"] for f in audit_directory(p)}
            self.assertIn("OSTICKET-002", rids)
            self.assertIn("OSTICKET-006", rids)


if __name__ == "__main__":
    unittest.main()
