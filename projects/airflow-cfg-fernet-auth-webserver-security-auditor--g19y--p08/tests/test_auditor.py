import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_airflow_cfg


class TestAirflowAuditorV2(unittest.TestCase):
    def test_redteam_bypasses_and_hardened(self):
        bypass = """
[CORE]
fernet_key = x ; inline comment pads length past 32 characters!
load_examples = "True"
[webserver]
secret_key = 00000000000000000000000000000000
expose_config = "True"
cookie_secure = False
[api]
auth_backends = none
access_control_allow_origins = *
"""
        ids = {f["rule_id"] for f in audit_airflow_cfg(bypass)}
        self.assertTrue({"AIRFLOW-CRYPTO-001", "AIRFLOW-CRYPTO-002", "AIRFLOW-WEB-001", "AIRFLOW-WEB-002", "AIRFLOW-API-001", "AIRFLOW-API-002", "AIRFLOW-DAG-001"}.issubset(ids))

        good = """
[core]
fernet_key = ${AIRFLOW__CORE__FERNET_KEY}
load_examples = False
[webserver]
secret_key = K9p!vR2$mX8#qL4@wN7&zT5^cB1*fH6
expose_config = False
cookie_secure = True
[api]
auth_backends = airflow.api.auth.backend.session
"""
        self.assertEqual(audit_airflow_cfg(good), [])


if __name__ == "__main__":
    unittest.main()
