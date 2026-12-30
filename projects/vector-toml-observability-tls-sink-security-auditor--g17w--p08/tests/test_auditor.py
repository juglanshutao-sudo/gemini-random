import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_vector_toml


class TestVectorAuditorV2(unittest.TestCase):
    def test_red_team_url_bypass_ipv6_file_traversal_and_default_secret(self):
        cfg = """
        [api]
        enabled = true
        address = "[::0]:8686"

        [sinks.out]
        type = "http"
        uri = "http://127.0.0.1.evil.com/ingest"
        api_key = "${FAKE:-hardcoded_secret}"
        [sinks.out.tls]
        verify_certificate = false

        [sinks.files]
        type = "file"
        path = "/var/log/vector/{{ host }}/{{ file }}.log"
        """
        ids = {f["rule_id"] for f in audit_vector_toml(cfg)}
        self.assertEqual(
            ids,
            {"VECTOR-API-001", "VECTOR-TLS-001", "VECTOR-NET-001", "VECTOR-CRED-001", "VECTOR-FILE-001"},
        )

    def test_hardened_vector_clean(self):
        cfg = """
        [api]
        enabled = true
        address = "127.0.0.1:8686"

        [sinks.out]
        type = "http"
        uri = "https://logs.example.com/ingest"
        api_key = "${VECTOR_API_KEY}"
        [sinks.out.tls]
        verify_certificate = true
        verify_hostname = true
        """
        self.assertEqual(audit_vector_toml(cfg), [])


if __name__ == "__main__":
    unittest.main()
