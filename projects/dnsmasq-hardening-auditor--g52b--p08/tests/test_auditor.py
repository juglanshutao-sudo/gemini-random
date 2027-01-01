import unittest
from src.auditor import audit_dnsmasq


class TestDnsmasqAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        with open("examples/insecure_dnsmasq.conf", encoding="utf-8") as f:
            ids = {x["rule_id"] for x in audit_dnsmasq(f.read())}
        self.assertIn("DNSMASQ-CVE-2026-2291-149676", ids)
        with open("examples/hardened_dnsmasq.conf", encoding="utf-8") as f:
            self.assertEqual(audit_dnsmasq(f.read()), [])

    def test_v2_rel_parsing_and_comma_listen(self):
        self.assertTrue(audit_dnsmasq("# dnsmasq_version: 2.91rel2\nbind-interfaces\n"))
        self.assertTrue(audit_dnsmasq("# dnsmasq_version: 2.92rel2-rc1\nbind-interfaces\n"))
        self.assertEqual(audit_dnsmasq("# dnsmasq_version: 2.92rel10\nbind-interfaces # ok\nenable-tftp=false\n"), [])
        ids = {x["rule_id"] for x in audit_dnsmasq("bind-interfaces\nlisten-address = 127.0.0.1,0.0.0.0\nuser = root\n")}
        self.assertIn("DNSMASQ-WILDCARD-LISTEN", ids)
        self.assertIn("DNSMASQ-RUN-AS-ROOT", ids)


if __name__ == "__main__":
    unittest.main()
