import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit

class TestAuditor(unittest.TestCase):
    def test_detects_vulnerable_config_and_emits_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  listmonk:\n    image: listmonk/listmonk:v6.0.0\n    environment:\n      LISTMONK_ADMIN_PASSWORD: listmonk\n      LISTMONK_db__password: listmonk\n      LISTMONK_db__ssl_mode: disable\n      LISTMONK_app__public_archive: 'true'\n")
            res = audit(compose_path=cpath)
            ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("LMONK-001", ids)
            self.assertEqual(res["sarif"]["version"], "2.1.0")
            self.assertGreaterEqual(len(res["findings"]), 3)

    def test_clean_hardened_config_passes(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  listmonk:\n    image: listmonk/listmonk:v6.0.1\n    environment:\n      LISTMONK_ADMIN_PASSWORD: 'Q9#wE2$rT5@yU8!iO1^pA4'\n      LISTMONK_db__password: 'M3#nB6$vC9@xZ2!lK5^jH8'\n      LISTMONK_db__ssl_mode: require\n      LISTMONK_app__public_archive: 'false'\n")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
