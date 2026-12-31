import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestCraftCMSAuditor(unittest.TestCase):
    def test_samples(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)

    def test_no_minecraft_fp_and_32char_key(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  minecraft:\n    image: itzg/minecraft-server:latest\n  craftcms:\n    image: craftcms/cms:5.9.14\n    environment:\n      - CRAFT_SECURITY_KEY=ShortKey123!\n      - CRAFT_DB_PASSWORD=W9#kP3!mV7@xL2qN5b\n      - CRAFT_ALLOW_ADMIN_CHANGES=true\n",
                encoding="utf-8",
            )
            fs = audit_directory(p)
            svcs = {f["service"] for f in fs}
            rids = {f["rule_id"] for f in fs}
            self.assertNotIn("minecraft", svcs)
            self.assertIn("CRAFT-003", rids)
            self.assertIn("CRAFT-006", rids)


if __name__ == "__main__":
    unittest.main()
