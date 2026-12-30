import unittest
from src.auditor import audit_clickhouse_xml


class TestClickHouseAuditor(unittest.TestCase):
    def test_insecure_xml(self):
        xml = """<clickhouse>
            <listen_host>::</listen_host>
            <http_port>8123</http_port>
            <interserver_http_port>9009</interserver_http_port>
            <display_secrets_in_show_and_select>1</display_secrets_in_show_and_select>
            <openSSL><server><verificationMode>none</verificationMode></server></openSSL>
            <users>
                <default>
                    <password></password>
                    <networks><ip>::/0</ip></networks>
                    <access_management>1</access_management>
                </default>
                <analyst>
                    <password>supersecret</password>
                </analyst>
            </users>
            <remote_servers><c1><shard><replica><password>plain</password></replica></shard></c1></remote_servers>
        </clickhouse>"""
        ids = {f.rule_id for f in audit_clickhouse_xml(xml)}
        for r in ("CHK-001", "CHK-002", "CHK-003", "CHK-004", "CHK-005", "CHK-006", "CHK-007", "CHK-008", "CHK-009"):
            self.assertIn(r, ids)

    def test_hardened_xml(self):
        xml = """<clickhouse>
            <listen_host>127.0.0.1</listen_host>
            <https_port>8443</https_port>
            <openSSL><server><verificationMode>strict</verificationMode></server></openSSL>
            <users>
                <admin>
                    <password_sha256_hex>e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855</password_sha256_hex>
                    <networks><ip>10.0.0.0/8</ip></networks>
                </admin>
            </users>
        </clickhouse>"""
        self.assertEqual(audit_clickhouse_xml(xml), [])


if __name__ == "__main__":
    unittest.main()
