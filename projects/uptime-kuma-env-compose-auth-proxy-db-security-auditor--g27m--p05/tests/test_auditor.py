import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit

class TestAuditor(unittest.TestCase):
    def test_detects_vulnerable_config_and_emits_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  uptime-kuma:\n    image: louislam/uptime-kuma:2.1.0\n    privileged: true\n    ports:\n      - '3001:3001'\n    volumes:\n      - /var/run/docker.sock:/var/run/docker.sock:ro\n    environment:\n      UPTIME_KUMA_TRUST_PROXY: 'true'\n      UPTIME_KUMA_DB_TYPE: mariadb\n      UPTIME_KUMA_DB_PASSWORD: changeme\n")
            res = audit(compose_path=cpath)
            ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("UKUMA-001", ids)
            self.assertEqual(res["sarif"]["version"], "2.1.0")
            self.assertGreaterEqual(len(res["findings"]), 3)

    def test_clean_hardened_config_passes(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  uptime-kuma:\n    image: louislam/uptime-kuma:2.2.0\n    ports:\n      - '127.0.0.1:3001:3001'\n    environment:\n      UPTIME_KUMA_DB_TYPE: sqlite\n")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
