import unittest, sys, subprocess, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from x509_audit import audit_pem_chain

class TestX509Audit(unittest.TestCase):
    def test_rsa1024_ecdsa_false_positive_guard_and_malformed_pem(self):
        with tempfile.TemporaryDirectory() as td:
            k1, c1 = Path(td)/"k1.pem", Path(td)/"c1.pem"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:1024", "-nodes",
                            "-keyout", str(k1), "-out", str(c1), "-days", "5",
                            "-subj", "/CN=test.local", "-addext", "basicConstraints=CA:FALSE"],
                           check=True, capture_output=True)
            ids1 = {f["id"] for f in audit_pem_chain(c1.read_text(), warn_days=30)}
            self.assertTrue({"TLS002", "TLS005", "TLS006", "TLS007"}.issubset(ids1))

            # ECDSA P-256 cert with 'rsa' in CN must NOT trigger TLS005
            k2, c2 = Path(td)/"k2.pem", Path(td)/"c2.pem"
            subprocess.run(["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(k2)], check=True, capture_output=True)
            subprocess.run(["openssl", "req", "-x509", "-key", str(k2), "-out", str(c2), "-days", "90",
                            "-subj", "/CN=rsa.example.com", "-addext", "subjectAltName=DNS:rsa.example.com"],
                           check=True, capture_output=True)
            ids2 = {f["id"] for f in audit_pem_chain(c2.read_text(), warn_days=30)}
            self.assertNotIn("TLS005", ids2)

            # Malformed PEM must return structured TLS009 instead of crashing
            bad = "-----BEGIN CERTIFICATE-----\nNOT_VALID_BASE64\n-----END CERTIFICATE-----\n"
            self.assertEqual(audit_pem_chain(bad)[0]["id"], "TLS009")

if __name__ == "__main__":
    unittest.main()
