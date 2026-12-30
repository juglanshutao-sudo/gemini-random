import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_minio_env, to_sarif


class TestMinioAuditorV2(unittest.TestCase):
    def test_red_team_bypasses_caught(self):
        cfg = """
        MINIO_ROOT_USER=minioadmin # prod user
        MINIO_ROOT_PASSWORD=minioadmin # prod pass
        MINIO_CERTS_DIR=
        MINIO_OPTS="--console-address=:9001"
        MINIO_KMS_SECRET_KEY=${KMS_KEY:-my-key:YWJjZGVmZ2hpamtsbW5vcHFyc3R1dnd4eXoxMjM0NTY=}
        POLICY='{"Statement":[{"Effect":"Allow","Principal":{"AWS":["*"]},"Action":["s3:*"]}]}'
        """
        ids = {f["rule_id"] for f in audit_minio_env(cfg)}
        self.assertEqual(ids, {"MINIO-CRED-001", "MINIO-TLS-001", "MINIO-NET-001", "MINIO-KMS-001", "MINIO-IAM-001"})
        self.assertEqual(to_sarif(audit_minio_env(cfg), "minio.env")["version"], "2.1.0")

    def test_hardened_clean(self):
        cfg = """
        MINIO_ROOT_USER=svc_minio_ops_prod
        MINIO_ROOT_PASSWORD=Str0ng!Rand0m#Passphrase99
        MINIO_CERTS_DIR=/etc/minio/certs
        MINIO_OPTS="--console-address=127.0.0.1:9001"
        MINIO_SERVER_URL=https://minio.internal:9000
        MINIO_KMS_SECRET_KEY=${KMS_KEY}
        """
        self.assertEqual(audit_minio_env(cfg), [])


if __name__ == "__main__":
    unittest.main()
