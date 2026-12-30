import unittest
from src.auditor import audit_clickhouse_xml, to_sarif, main


class TestClickHouseAuditorV2(unittest.TestCase):
    def test_dual_http_https_empty_sha_and_readonly(self):
        xml = """<clickhouse>
            <listen_host>::0</listen_host>
            <http_port>8123</http_port>
            <https_port>8443</https_port>
            <profiles><default><readonly>0</readonly></default></profiles>
            <users>
                <empty_sha><password_sha256_hex/></empty_sha>
                <no_auth><networks><ip>::0/0</ip></networks></no_auth>
            </users>
        </clickhouse>"""
        findings = audit_clickhouse_xml(xml)
        ids = {f.rule_id for f in findings}
        for r in ("CHK-001", "CHK-004", "CHK-006", "CHK-010"):
            self.assertIn(r, ids)
        self.assertEqual(to_sarif(findings)["version"], "2.1.0")

    def test_xxe_rejected_and_hardened_ok(self):
        xxe = "<!DOCTYPE foo [<!ENTITY xxe 'boom'>]><clickhouse/>"
        with self.assertRaises(ValueError):
            audit_clickhouse_xml(xxe)
        hardened = """<clickhouse>
            <listen_host>127.0.0.1</listen_host>
            <https_port>8443</https_port>
            <openSSL><server><verificationMode>strict</verificationMode></server></openSSL>
            <users><admin>
                <password_sha256_hex>e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855</password_sha256_hex>
                <networks><ip>10.0.0.0/8</ip></networks>
            </admin></users>
        </clickhouse>"""
        self.assertEqual(audit_clickhouse_xml(hardened), [])
        self.assertEqual(main(["/nonexistent/config.xml"]), 2)


if __name__ == "__main__":
    unittest.main()
