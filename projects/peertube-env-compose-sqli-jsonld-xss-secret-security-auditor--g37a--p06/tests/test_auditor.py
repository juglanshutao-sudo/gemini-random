import os, tempfile, unittest
from src.rules import audit_directory


class TestPeerTubeAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("PT-002", ids)
        self.assertIn("PT-003", ids)
        self.assertIn("PT-004", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_flow_syntax_and_sidecar_exclusion(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compose.yml"), "w") as f:
                f.write(
                    "services:\n"
                    "  peertube-postgres:\n    image: postgres:15-alpine\n"
                    "  peertube:\n    image: chocobozzz/peertube:v8.2.2-bookworm\n"
                    "    environment: {PEERTUBE_SECRET: \"weak\", PEERTUBE_WEBSERVER_HTTPS: \"false\"}\n"
                    "    ports: [\"0.0.0.0:9000:9000\"]\n"
                )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertEqual(ids, {"PT-004", "PT-005", "PT-006"})
