import unittest, sys, subprocess, tempfile, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from x509_audit import audit_pem_chain

class TestX509Audit(unittest.TestCase):
    def test_weak_rsa1024_no_san_and_expiry(self):
        with tempfile.TemporaryDirectory() as td:
            key = Path(td) / "k.pem"
            cert = Path(td) / "c.pem"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:1024", "-nodes",
                            "-keyout", str(key), "-out", str(cert), "-days", "5",
                            "-subj", "/CN=test.local", "-addext", "basicConstraints=CA:FALSE"], check=True, capture_output=True)
            pem = cert.read_text()
            findings = audit_pem_chain(pem, warn_days=30)
            ids = {f["id"] for f in findings}
            self.assertTrue({"TLS002", "TLS005", "TLS006", "TLS007"}.issubset(ids))

if __name__ == "__main__":
    unittest.main()
